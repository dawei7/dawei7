FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY public/ /usr/share/nginx/html/

# The installer is too large for git. The public release asset is copied into the
# image so the website itself can hand it to a learner.
RUN apk add --no-cache curl \
 && curl -fsSL -o /usr/share/nginx/html/desktop/Professor-Euler-8.11.0.exe \
      https://github.com/dawei7/dawei7/releases/download/desktop-8.11.0/Professor-Euler-8.11.0.exe \
 && echo '72bbbff60395f424c8e537e43fe9dd6444d51c991eddc1d8b0f94b24dee87115  /usr/share/nginx/html/desktop/Professor-Euler-8.11.0.exe' | sha256sum -c - \
 && apk del curl

EXPOSE 8080
