#!/usr/bin/env python3
# 모든 HTML <head>에 보안 메타 헤더(CSP 포함)를 삽입한다. 이미 있으면 건너뛴다.
import pathlib, sys

CSP = (
    "default-src 'self'; "
    "script-src 'self' https://static.cloudflareinsights.com "
    "https://pagead2.googlesyndication.com https://*.googlesyndication.com "
    "https://googleads.g.doubleclick.net https://*.doubleclick.net "
    "https://tpc.googlesyndication.com "
    "https://www.google.com https://*.google.com "
    "https://www.gstatic.com https://*.gstatic.com "
    "https://ep1.adtrafficquality.google https://ep2.adtrafficquality.google https://*.adtrafficquality.google "
    "https://fundingchoicesmessages.google.com https://www.googleadservices.com "
    "https://cdn.jsdelivr.net "
    "https://www.googletagmanager.com; "  # GA4(gtag.js)
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com https://www.gstatic.com; "
    "font-src 'self' data: https://cdn.jsdelivr.net https://fonts.gstatic.com https://www.gstatic.com; "
    "img-src 'self' data: https:; "
    "connect-src 'self' https://cloudflareinsights.com https://static.cloudflareinsights.com "
    "https://pagead2.googlesyndication.com https://*.googlesyndication.com "
    "https://googleads.g.doubleclick.net https://*.doubleclick.net "
    "https://www.google.com https://*.google.com "
    "https://ep1.adtrafficquality.google https://ep2.adtrafficquality.google https://*.adtrafficquality.google "
    "https://fundingchoicesmessages.google.com https://cdn.jsdelivr.net "
    "https://www.google-analytics.com https://*.google-analytics.com "
    "https://*.analytics.google.com https://www.googletagmanager.com; "  # GA4 수집
    "frame-src 'self' https:; "
    "media-src 'self'; "
    "manifest-src 'self'; "
    "worker-src 'self' blob:; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "upgrade-insecure-requests"
)

PERMISSIONS = (
    "camera=(), microphone=(), geolocation=(), payment=(), usb=(), "
    "serial=(), hid=(), idle-detection=(), screen-wake-lock=(), "
    "accelerometer=(), gyroscope=(), magnetometer=(), display-capture=(), "
    "interest-cohort=(), browsing-topics=()"
)

ANCHOR = '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'

BLOCK = f'''{ANCHOR}
<!-- 보안 헤더: 애드센스(adsbygoogle.js·Mediapartners-Google)와 폰트 CDN을 막지 않는 범위에서 설정 -->
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta http-equiv="X-Content-Type-Options" content="nosniff">
<meta http-equiv="Permissions-Policy" content="{PERMISSIONS}">'''

files = sorted(pathlib.Path('.').glob('*.html')) + sorted(pathlib.Path('guides').glob('*.html'))
changed = 0
for f in files:
    text = f.read_text(encoding='utf-8')
    if 'Content-Security-Policy' in text:
        print('skip (already set):', f)
        continue
    if ANCHOR not in text:
        print('ERROR no viewport anchor:', f); sys.exit(1)
    f.write_text(text.replace(ANCHOR, BLOCK, 1), encoding='utf-8')
    changed += 1
    print('updated:', f)
print('total updated:', changed)
