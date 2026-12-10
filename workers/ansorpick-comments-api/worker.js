/**
 * 앤서픽 매거진 댓글 API — Cloudflare Worker + D1 + Turnstile
 *
 * 경로: https://minmax10.com/api/comments  (Workers Route: minmax10.com/api/comments*)
 *   GET    /api/comments?slug=<slug>        댓글 목록(등록순)
 *   POST   /api/comments                    댓글 등록 {slug,nickname,content,password,turnstileToken}
 *   DELETE /api/comments                    본인/관리자 삭제 {id,password} 또는 헤더 x-admin-key
 *   GET    /api/comments/count?slugs=a,b    글별 댓글 수(선택 기능)
 *
 * 바인딩/시크릿
 *   DB              D1 바인딩 (ansorpick-comments)
 *   TURNSTILE_SECRET Turnstile 시크릿 키
 *   ADMIN_KEY       관리자 삭제 키 (x-admin-key 헤더)
 *   HASH_PEPPER     비밀번호·IP 해시용 서버 측 페퍼
 *
 * 저장 값 중 pass_hash, ip_hash 는 어떤 응답에도 포함하지 않는다.
 */

const ALLOWED_ORIGIN = 'https://minmax10.com';
const SLUG_RE = /^[a-z0-9][a-z0-9-]{0,63}$/;
const LIMITS = {
  nickname: { min: 1, max: 20 },
  content: { min: 2, max: 1000 },
  password: { min: 4, max: 20 },
};
const RATE_WINDOW_MIN = 10; // 분
const RATE_MAX = 3; // 같은 IP에서 창 안에 허용되는 등록 수
const LIST_LIMIT = 200;

/* ---------- 응답 ---------- */

function baseHeaders(extra) {
  return {
    'content-type': 'application/json; charset=utf-8',
    // 프록시/엣지 캐시 금지 — Cache Rules 의 Cache Everything 보다 우선한다.
    'cache-control': 'no-store, no-cache, must-revalidate, max-age=0',
    'cdn-cache-control': 'no-store',
    'x-content-type-options': 'nosniff',
    'referrer-policy': 'no-referrer',
    'access-control-allow-origin': ALLOWED_ORIGIN,
    'access-control-allow-methods': 'GET, POST, DELETE, OPTIONS',
    'access-control-allow-headers': 'content-type, x-admin-key',
    'access-control-max-age': '86400',
    vary: 'Origin',
    ...extra,
  };
}

function json(body, status = 200, extra) {
  return new Response(JSON.stringify(body), { status, headers: baseHeaders(extra) });
}

function fail(status, code, message) {
  return json({ ok: false, code, message }, status);
}

/* ---------- 유틸 ---------- */

const enc = new TextEncoder();

function bytesToHex(bytes) {
  let out = '';
  for (const b of bytes) out += b.toString(16).padStart(2, '0');
  return out;
}

function hexToBytes(hex) {
  const out = new Uint8Array(hex.length / 2);
  for (let i = 0; i < out.length; i++) out[i] = parseInt(hex.substr(i * 2, 2), 16);
  return out;
}

/** 글자 수(코드포인트) 기준 길이 — 한글 1자 = 1 */
function charLen(str) {
  return [...str].length;
}

/** 제어문자 제거 + 공백 정리 */
function clean(str) {
  return String(str)
    // eslint-disable-next-line no-control-regex
    .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g, '')
    .replace(/\r\n?/g, '\n')
    .trim();
}

function timingSafeEqual(a, b) {
  if (typeof a !== 'string' || typeof b !== 'string') return false;
  const ab = enc.encode(a);
  const bb = enc.encode(b);
  if (ab.length !== bb.length) return false;
  let diff = 0;
  for (let i = 0; i < ab.length; i++) diff |= ab[i] ^ bb[i];
  return diff === 0;
}

/**
 * 비밀번호 해시: HMAC-SHA256(pepper, salt + password)
 * 무료 플랜의 CPU 한도(호출당 10ms) 안에서 돌도록 저비용 KDF를 쓴다.
 * DB가 통째로 유출돼도 pepper(Worker 시크릿)가 없으면 오프라인 대입이 불가능하다.
 */
async function hashPassword(password, saltHex, pepper) {
  const salt = saltHex ? hexToBytes(saltHex) : crypto.getRandomValues(new Uint8Array(16));
  const key = await crypto.subtle.importKey(
    'raw',
    enc.encode(pepper),
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign'],
  );
  const pw = enc.encode(password);
  const msg = new Uint8Array(salt.length + pw.length);
  msg.set(salt, 0);
  msg.set(pw, salt.length);
  const sig = new Uint8Array(await crypto.subtle.sign('HMAC', key, msg));
  const digest = bytesToHex(sig);
  return saltHex ? digest : `hmac$${bytesToHex(salt)}$${digest}`;
}

async function verifyPassword(password, stored, pepper) {
  if (typeof stored !== 'string') return false;
  const parts = stored.split('$');
  if (parts.length !== 3 || parts[0] !== 'hmac') return false;
  const computed = await hashPassword(password, parts[1], pepper);
  return timingSafeEqual(computed, parts[2]);
}

async function sha256Hex(text) {
  const digest = await crypto.subtle.digest('SHA-256', enc.encode(text));
  return bytesToHex(new Uint8Array(digest));
}

async function ipHash(ip, pepper) {
  // IP 자체는 저장하지 않는다. pepper가 있어야만 되짚을 수 있는 값만 남긴다.
  return (await sha256Hex(`ip:${pepper}:${ip}`)).slice(0, 40);
}

/* ---------- Turnstile ---------- */

async function verifyTurnstile(token, secret, ip) {
  if (!token || typeof token !== 'string') return false;
  const body = new URLSearchParams();
  body.set('secret', secret);
  body.set('response', token);
  if (ip) body.set('remoteip', ip);
  try {
    const res = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
      method: 'POST',
      body,
      headers: { 'content-type': 'application/x-www-form-urlencoded' },
    });
    if (!res.ok) return false;
    const out = await res.json();
    return out && out.success === true;
  } catch {
    return false;
  }
}

/* ---------- 핸들러 ---------- */

async function listComments(request, env) {
  const slug = (new URL(request.url).searchParams.get('slug') || '').trim();
  if (!SLUG_RE.test(slug)) return fail(400, 'bad_slug', '글 주소가 올바르지 않습니다.');
  const { results } = await env.DB.prepare(
    'SELECT id, nickname, content, created_at FROM comments WHERE slug = ? ORDER BY id ASC LIMIT ?',
  )
    .bind(slug, LIST_LIMIT)
    .all();
  const comments = (results || []).map((row) => ({
    id: row.id,
    nickname: row.nickname,
    content: row.content,
    created_at: row.created_at,
  }));
  return json({ ok: true, slug, count: comments.length, comments });
}

async function createComment(request, env) {
  let payload;
  try {
    payload = await request.json();
  } catch {
    return fail(400, 'bad_json', '요청을 읽지 못했습니다.');
  }
  if (!payload || typeof payload !== 'object') return fail(400, 'bad_json', '요청을 읽지 못했습니다.');

  const slug = clean(payload.slug || '');
  const nickname = clean(payload.nickname || '');
  const content = clean(payload.content || '');
  const password = String(payload.password || '');
  const token = payload.turnstileToken || payload['cf-turnstile-response'] || '';

  if (!SLUG_RE.test(slug)) return fail(400, 'bad_slug', '글 주소가 올바르지 않습니다.');

  const nicknameLen = charLen(nickname);
  if (nicknameLen < LIMITS.nickname.min || nicknameLen > LIMITS.nickname.max) {
    return fail(400, 'bad_nickname', '이름은 1~20자로 적어 주세요.');
  }
  const contentLen = charLen(content);
  if (contentLen < LIMITS.content.min || contentLen > LIMITS.content.max) {
    return fail(400, 'bad_content', '댓글은 2~1000자로 적어 주세요.');
  }
  if (charLen(password) < LIMITS.password.min || charLen(password) > LIMITS.password.max) {
    return fail(400, 'bad_password', '비밀번호는 4~20자로 정해 주세요.');
  }
  // 같은 링크만 잔뜩 붙인 도배글 차단
  const linkCount = (content.match(/https?:\/\//gi) || []).length;
  if (linkCount > 2) return fail(400, 'bad_content', '링크는 두 개까지만 넣을 수 있습니다.');

  if (!env.TURNSTILE_SECRET) return fail(500, 'not_configured', '잠시 후 다시 시도해 주세요.');
  const ip = request.headers.get('CF-Connecting-IP') || '';
  const turnstileOk = await verifyTurnstile(token, env.TURNSTILE_SECRET, ip);
  if (!turnstileOk) {
    return fail(403, 'turnstile_failed', '사람인지 확인하지 못했습니다. 새로고침 후 다시 시도해 주세요.');
  }

  const iph = ip ? await ipHash(ip, env.HASH_PEPPER || '') : null;

  if (iph) {
    const since = new Date(Date.now() - RATE_WINDOW_MIN * 60 * 1000).toISOString();
    const row = await env.DB.prepare(
      'SELECT COUNT(*) AS n FROM comments WHERE ip_hash = ? AND created_at > ?',
    )
      .bind(iph, since)
      .first();
    if (row && row.n >= RATE_MAX) {
      return fail(429, 'rate_limited', '댓글이 너무 잦습니다. 잠시 뒤에 다시 써 주세요.');
    }
  }

  const now = new Date().toISOString();
  const passHash = await hashPassword(password, null, env.HASH_PEPPER || '');
  const stmt = await env.DB.prepare(
    'INSERT INTO comments (slug, nickname, content, pass_hash, ip_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)',
  )
    .bind(slug, nickname, content, passHash, iph, now)
    .run();

  const id = stmt && stmt.meta ? stmt.meta.last_row_id : null;
  return json(
    { ok: true, comment: { id, nickname, content, created_at: now } },
    201,
  );
}

async function deleteComment(request, env) {
  let payload;
  try {
    payload = await request.json();
  } catch {
    return fail(400, 'bad_json', '요청을 읽지 못했습니다.');
  }
  const id = Number(payload && payload.id);
  if (!Number.isInteger(id) || id <= 0) return fail(400, 'bad_id', '댓글 번호가 올바르지 않습니다.');

  const row = await env.DB.prepare('SELECT id, slug, pass_hash FROM comments WHERE id = ?')
    .bind(id)
    .first();
  if (!row) return fail(404, 'not_found', '이미 지워졌거나 없는 댓글입니다.');

  const adminHeader = request.headers.get('x-admin-key') || '';
  const isAdmin = Boolean(env.ADMIN_KEY) && timingSafeEqual(adminHeader, env.ADMIN_KEY);

  if (!isAdmin) {
    const password = String((payload && payload.password) || '');
    if (charLen(password) < LIMITS.password.min || charLen(password) > LIMITS.password.max) {
      return fail(400, 'bad_password', '비밀번호가 올바르지 않습니다.');
    }
    const okPass = await verifyPassword(password, row.pass_hash, env.HASH_PEPPER || '');
    if (!okPass) return fail(403, 'forbidden', '비밀번호가 맞지 않습니다.');
    // 다른 글의 댓글을 잘못 지우지 않도록 slug까지 확인
    const slug = clean((payload && payload.slug) || '');
    if (slug && slug !== row.slug) return fail(400, 'bad_slug', '글 주소가 맞지 않습니다.');
  }

  const res = await env.DB.prepare('DELETE FROM comments WHERE id = ?').bind(id).run();
  const deleted = res && res.meta ? res.meta.changes : 0;
  if (!deleted) return fail(409, 'not_deleted', '삭제하지 못했습니다. 잠시 뒤 다시 시도해 주세요.');
  return json({ ok: true, id });
}

async function countComments(request, env) {
  const raw = new URL(request.url).searchParams.get('slugs') || '';
  const slugs = raw
    .split(',')
    .map((s) => s.trim())
    .filter((s) => SLUG_RE.test(s))
    .slice(0, 50);
  if (!slugs.length) return json({ ok: true, counts: {} });
  const holes = slugs.map(() => '?').join(',');
  const { results } = await env.DB.prepare(
    `SELECT slug, COUNT(*) AS n FROM comments WHERE slug IN (${holes}) GROUP BY slug`,
  )
    .bind(...slugs)
    .all();
  const counts = Object.fromEntries(slugs.map((s) => [s, 0]));
  for (const row of results || []) counts[row.slug] = row.n;
  return json({ ok: true, counts });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, '') || '/';

    if (request.method === 'OPTIONS') {
      return new Response(null, { status: 204, headers: baseHeaders() });
    }
    if (path !== '/api/comments' && path !== '/api/comments/count') {
      return fail(404, 'not_found', '없는 주소입니다.');
    }
    if (!env.DB) return fail(500, 'not_configured', '잠시 후 다시 시도해 주세요.');

    try {
      if (path === '/api/comments/count') {
        if (request.method !== 'GET') return fail(405, 'method_not_allowed', '허용되지 않은 요청입니다.');
        return await countComments(request, env);
      }
      if (request.method === 'GET') return await listComments(request, env);
      if (request.method === 'POST') return await createComment(request, env);
      if (request.method === 'DELETE') return await deleteComment(request, env);
      return fail(405, 'method_not_allowed', '허용되지 않은 요청입니다.');
    } catch (err) {
      // D1 오류 등 — 내부 사정은 응답에 담지 않는다.
      return fail(500, 'server_error', '잠시 후 다시 시도해 주세요.');
    }
  },
};
