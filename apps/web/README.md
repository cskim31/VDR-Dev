# Web application — Next.js + TypeScript

Presentation layer for company admins and invited investors. It must not be the authority for permissions. All protected data and mutations go through FastAPI; every report citation must be authorized server-side.

The current page is a development-only landing/status screen with a same-origin health proxy. It contains no VDR workflows or protected data. Run `npm ci && npm run dev` from this directory after starting the FastAPI service.
