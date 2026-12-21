FROM alpine:3.22 AS showcase
COPY showcase-pdfs.sha256 /tmp/showcase-pdfs.sha256
WORKDIR /pdfs
RUN apk add --no-cache curl unzip \
 && curl -fLsS --retry 3 -o /tmp/pdfs.zip https://github.com/dawei7/dawei7/releases/download/algebra1-free-v4/algebra1-free-v4.zip \
 && echo '85ea8d8d0dad0b971272055105f14693e96a958cf614ca827480363a7c8b8496  /tmp/pdfs.zip' | sha256sum -c - \
 && unzip -q /tmp/pdfs.zip \
 && test "$(find . -mindepth 1 | wc -l)" -eq 80 \
 && sha256sum -c /tmp/showcase-pdfs.sha256

FROM alpine:3.22 AS library
RUN apk add --no-cache curl unzip python3
WORKDIR /library
COPY first-workbooks.sha256 ./
RUN curl -fLsS --retry 3 -o /tmp/books.zip https://github.com/dawei7/dawei7/releases/download/first-workbooks-multi-2/first-workbooks.zip \
 && echo '4e6c238d434fda86b93c25d8c49ebb93ad46dbe3da82b64871ae9401274f4cfb  /tmp/books.zip' | sha256sum -c - \
 && mkdir -p /site/workbooks/files && cd /site/workbooks/files \
 && unzip -q /tmp/books.zip \
 && test "$(find . -mindepth 1 | wc -l)" -eq "$(wc -l < /library/first-workbooks.sha256)" \
 && sha256sum -c /library/first-workbooks.sha256 \
 && chmod 0644 ./*.pdf
# Bundle the PDF.js viewer locally. No learner requests go to a third party.
RUN curl -fLsS --retry 3 -o /tmp/pdfjs.tgz https://registry.npmjs.org/pdfjs-dist/-/pdfjs-dist-5.4.624.tgz \
 && echo '5c387457cd03cc2e7b9c9b1ed642e8148d1ba44c3b8e5b5b771526feb24b61b9  /tmp/pdfjs.tgz' | sha256sum -c - \
 && mkdir -p /site/workbooks/pdfjs \
 && tar -xzf /tmp/pdfjs.tgz package/build/pdf.min.mjs package/build/pdf.worker.min.mjs package/LICENSE \
 && cp package/LICENSE /site/workbooks/pdfjs/LICENSE.txt \
 && cp package/build/pdf.min.mjs /site/workbooks/pdfjs/pdf.js \
 && cp package/build/pdf.worker.min.mjs /site/workbooks/pdfjs/worker.js
COPY public/index.html ./public/index.html
COPY public/algebra-1/index.html ./public/algebra-1/index.html
COPY localize.py locales.json workbooks.json library.py contents.py curriculum-map.json map.html showcase-pdfs.sha256 ./
RUN python3 library.py /site

FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY public/ /usr/share/nginx/html/

# The installer is too large for git. The public release asset is copied into the
# image so the website itself can hand it to a learner.
RUN apk add --no-cache curl \
 && curl -fsSL -o /usr/share/nginx/html/desktop/Professor-Euler-8.13.0.exe \
      https://github.com/dawei7/dawei7/releases/download/desktop-8.13.0/Professor-Euler-8.13.0.exe \
 && echo '30ad0eca792e259011f7b985d51746c5ee915634cb86eef6c72dd9e504184610  /usr/share/nginx/html/desktop/Professor-Euler-8.13.0.exe' | sha256sum -c - \
 && apk del curl

COPY --from=showcase /pdfs/ /usr/share/nginx/html/algebra-1/files/
COPY --from=library /site/ /usr/share/nginx/html/
RUN --mount=type=bind,source=showcase-pdfs.sha256,target=/tmp/showcase-pdfs.sha256,readonly \
    test "$(find /usr/share/nginx/html/algebra-1/files -maxdepth 1 -type f | wc -l)" -eq 80 \
 && cd /usr/share/nginx/html/algebra-1/files \
 && sha256sum -c /tmp/showcase-pdfs.sha256

# Check permissions with the same account as the nginx workers.
USER nginx
RUN --mount=type=bind,source=first-workbooks.sha256,target=/tmp/first-workbooks.sha256,readonly \
    cd /usr/share/nginx/html/workbooks/files \
 && sha256sum -c /tmp/first-workbooks.sha256
USER root

EXPOSE 8080
