FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY public/ /usr/share/nginx/html/

# The installer is too large for git. The public release asset is copied into the
# image so the website itself can hand it to a learner.
RUN apk add --no-cache curl \
 && curl -fsSL -o /usr/share/nginx/html/desktop/Professor-Euler-8.12.0.exe \
      https://github.com/dawei7/dawei7/releases/download/desktop-8.12.0/Professor-Euler-8.12.0.exe \
 && echo '741defa518d9bc47e57822d56bf27edc4fac09c6724350f1d95ed48f13746840  /usr/share/nginx/html/desktop/Professor-Euler-8.12.0.exe' | sha256sum -c - \
 && apk del curl

EXPOSE 8080
