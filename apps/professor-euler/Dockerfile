FROM alpine:3.22 AS showcase
COPY showcase-pdfs.sha256 /tmp/showcase-pdfs.sha256
WORKDIR /pdfs
RUN apk add --no-cache curl unzip \
 && curl -fLsS --retry 3 -o /tmp/pdfs.zip https://github.com/dawei7/dawei7/releases/download/algebra1-free-v3/algebra1-free-v3.zip \
 && echo 'a703c0cc40b532548a95750ec6a5f18f32d2160e66ea7b68a015c4c71de9242a  /tmp/pdfs.zip' | sha256sum -c - \
 && unzip -q /tmp/pdfs.zip \
 && test "$(find . -mindepth 1 | wc -l)" -eq 54 \
 && sha256sum -c /tmp/showcase-pdfs.sha256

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

COPY --from=showcase /pdfs/ /usr/share/nginx/html/algebra-1/files/
RUN --mount=type=bind,source=showcase-pdfs.sha256,target=/tmp/showcase-pdfs.sha256,readonly \
    test "$(find /usr/share/nginx/html/algebra-1/files -maxdepth 1 -type f | wc -l)" -eq 54 \
 && cd /usr/share/nginx/html/algebra-1/files \
 && sha256sum -c /tmp/showcase-pdfs.sha256

EXPOSE 8080
