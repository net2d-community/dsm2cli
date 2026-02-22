FROM nginx:alpine

# Apaga o conteúdo padrão
RUN rm -rf /usr/share/nginx/html/*

# Copia o UI estático (index.html, app.js, templates/)
COPY . /usr/share/nginx/html

EXPOSE 80