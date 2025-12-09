FROM node:22

WORKDIR /app

COPY . .

RUN npm install

RUN npm run build

RUN npm install -g serve

EXPOSE 8080

CMD ["serve", "-s", "dist", "-l", "8080"]

# docker build -t my-frontend .
# docker run -d -p 8080:8080 --name my-frontend-container my-frontend