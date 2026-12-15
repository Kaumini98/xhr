# Web app image for local development: runs the Vite dev server on port 5173.
FROM node:22-alpine

# Run as the image's normal "node" user, not root. The app folder belongs to it,
# because Vite writes small temporary files there when it starts.
RUN mkdir /app && chown node:node /app
WORKDIR /app
USER node

# Install packages first (cached until package.json or package-lock.json changes).
COPY --chown=node:node package.json package-lock.json .npmrc ./
RUN npm ci

COPY --chown=node:node . .

EXPOSE 5173
CMD ["npm", "run", "dev"]
