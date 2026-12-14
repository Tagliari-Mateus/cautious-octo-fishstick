# Interface web — pré-dimensionamento fotovoltaico

Vite 8 · React 19 com React Compiler · TypeScript 6 · CSS puro · Vitest.
Dependências de runtime: apenas `react` e `react-dom`.

| Comando | Descrição |
|---|---|
| `npm run dev` | servidor de desenvolvimento (proxy `/api` → `VITE_PROXY_TARGET`, padrão `http://localhost:8000`) |
| `npm run build` | verificação de tipos + build de produção em `dist/` |
| `npm test` | testes unitários e de componente |
| `npm run lint` · `npm run format` | ESLint · Prettier |
| `npm run gen:api` | regenera `src/api/schema.d.ts` do OpenAPI (`API_URL`, padrão `http://localhost:8000`) |

Documentação completa no `README.md` da raiz do repositório.
