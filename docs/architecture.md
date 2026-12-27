# Architecture

The local FastAPI service exposes source metadata, stored runs, lessons and observable events. The React application reads these contracts through the Vite proxy. A deterministic import builds Musical Context from GP3 and MP3. A bounded tutor tool layer reads that context. The first lesson is produced in an offline Codex research run and persisted separately from the source analysis.

The planned provider adapter may call a model with bounded tools. No external model request is needed to serve the stored lesson. Local files in workspace hold private inputs and generated outputs. FastAPI OpenAPI describes the API contracts.
