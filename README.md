# VendorBridge Catalog API

Lab pra bateria de exercícios da COPAS SEC.

Simula uma API de catálogo de compras (produtos, jobs de importação, inspeção de feed de fornecedor). Serve pra treinar request/response HTTP, validação, rotas esquisitas, métodos e segmentação de rede entre containers — tudo local, com Docker.

## Sobe aí

```bash
cp .env.example .env
make up
bash scripts/wait-for-api.sh
```

## Onde mexe

| o quê | onde |
| --- | --- |
| API + UI | http://127.0.0.1:8000 |
| docs | http://127.0.0.1:8000/docs |
| feed público | http://127.0.0.1:8081/catalog.json |

## Comandos úteis

```bash
make down      # para
make reset     # zera volume também
make test
make smoke
bash scripts/capture-http.sh nome-do-caso curl -i -sS http://127.0.0.1:8000/health
```

Payloads de exemplo em `tools/requests/`.
