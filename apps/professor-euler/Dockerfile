FROM ghcr.io/dawei7/professor-euler@sha256:403258679a767ba0979012390c55900ba23956890a9aadccde54d3f5762631d5 AS algebra1_showcase_seed
FROM ghcr.io/dawei7/professor-euler@sha256:3a44fbc1256831aff6040a121825786efebaa1e1c42be445666eb2ca7e5385f9 AS algebra1_nl_seed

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

# Take only the reviewed Algebra 1 PDFs from the pinned public Euler image.
COPY --from=algebra1_showcase_seed /usr/share/nginx/html/algebra-1/files/ /usr/share/nginx/html/algebra-1/files/
COPY --from=algebra1_nl_seed /usr/share/nginx/html/algebra-1/files/ /usr/share/nginx/html/algebra-1/files/
RUN --mount=type=bind,source=showcase-pdfs.sha256,target=/tmp/showcase-pdfs.sha256,readonly \
    test "$(find /usr/share/nginx/html/algebra-1/files -maxdepth 1 -type f | wc -l)" -eq 30 \
 && cd /usr/share/nginx/html/algebra-1/files \
 && sha256sum -c /tmp/showcase-pdfs.sha256

EXPOSE 8080
