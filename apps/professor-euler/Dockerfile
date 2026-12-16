FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY public/ /usr/share/nginx/html/

# The installer is too large for git. The public release asset is copied into the
# image so the website itself can hand it to a learner.
RUN apk add --no-cache curl \
 && curl -fsSL -o /usr/share/nginx/html/desktop/Professor-Euler-8.10.1.exe \
      https://github.com/dawei7/dawei7/releases/download/desktop-8.10.1/Professor-Euler-8.10.1.exe \
 && echo '34ad61b0d746e63a05bbb17ee5f60c168ab51c1f722d74f9bbb9d8325efa8770  /usr/share/nginx/html/desktop/Professor-Euler-8.10.1.exe' | sha256sum -c - \
 && apk del curl

EXPOSE 8080
