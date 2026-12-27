FROM node:24-slim
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY app app
COPY public public
COPY *.mjs *.js tsconfig.json ./
ENV API_URL=http://api:8000
RUN npm run build
USER node
CMD ["npm","start"]
