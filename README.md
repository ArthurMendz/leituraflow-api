# LeituraFlow API

API em **Python + FastAPI** para organizar livros e manter o hábito de leitura.

A maioria dos apps mistura o livro com o hábito: quando o livro acaba, o acompanhamento acaba junto. Aqui são dois conceitos separados:

- **Rotina (contínua):** "leio 20 minutos por noite, de segunda a sexta". Continua valendo quando o livro muda.
- **Ciclo de leitura (temporário):** o livro atual, com prazo opcional. Ao terminar, vai para o histórico e o próximo da fila assume a mesma rotina.

## O que ela faz

- Catálogo de livros, com busca externa na [Open Library](https://openlibrary.org)
- Estante com status, prioridade e no máximo um livro em leitura por vez
- Check-in diário com minutos e páginas
- Status do dia, sequência de dias (*streak*), percentual do livro e ritmo de leitura
- Alertas de prazo apertado, prazo vencido e dias pendentes
- Notas e citações por página, e estatísticas gerais

## Tecnologias

FastAPI · Pydantic · SQLAlchemy 2 · SQLite · Alembic · httpx · Pytest

## Como rodar

Requer Python 3.11 ou superior.

```bash
git clone https://github.com/ArthurMendz/leituraflow-api.git
cd leituraflow-api
python -m venv .venv
```

Ative o ambiente virtual:

```bash
.venv\Scripts\activate         # Windows
source .venv/bin/activate      # Linux e macOS
```

Instale as dependências, crie o banco e suba o servidor:

```bash
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

A documentação interativa fica em <http://127.0.0.1:8000/docs>.

## Testes

```bash
python -m pytest
```

Os testes usam um banco em memória e não acessam a internet.

## Exemplo de uso

| Passo | Requisição | Corpo |
|---|---|---|
| 1. Definir a rotina | `PUT /routine` | `{"daily_minutes": 20, "period": "noite", "active_days": ["seg", "ter", "qua", "qui", "sex"]}` |
| 2. Cadastrar o livro | `POST /books` | `{"title": "Cosmos", "authors": "Carl Sagan", "total_pages": 396}` |
| 3. Pôr na estante | `POST /shelf` | `{"book_id": 1}` |
| 4. Começar a ler | `POST /shelf/1/start` | `{"target_days": 30}` |
| 5. Fazer check-in | `POST /sessions` | `{"minutes": 25, "end_page": 18}` |
| 6. Ver o dia | `GET /progress` | |
| 7. Concluir e seguir | `POST /shelf/1/finish` | `{"rating": 5, "start_next": true}` |

## Endpoints

| Grupo | Rotas |
|---|---|
| Livros | `POST /books` · `GET /books` · `GET /books/{id}` · `PATCH /books/{id}` · `GET /books/search` |
| Estante | `POST /shelf` · `GET /shelf` · `GET /shelf/{id}` · `PATCH /shelf/{id}` · `DELETE /shelf/{id}` |
| Leitura | `POST /shelf/{id}/start` · `POST /shelf/{id}/finish` · `GET /shelf/{id}/progress` |
| Rotina | `GET /routine` · `PUT /routine` |
| Check-ins | `POST /sessions` · `GET /sessions` · `DELETE /sessions/{id}` |
| Acompanhamento | `GET /progress` · `GET /alerts` · `GET /stats` |
| Notas | `POST /shelf/{id}/notes` · `GET /shelf/{id}/notes` · `DELETE /notes/{id}` |
| Sistema | `GET /health` |

## Estrutura

```
app/
├── main.py       cria a aplicação, registra as rotas e traduz erros para HTTP
├── routes/       recebe a requisição e devolve a resposta
├── schemas/      valida o que entra e define o que sai
├── services/     regras de negócio, sem conhecer HTTP
├── models/       tabelas do banco
└── database/     conexão e sessão
migrations/       histórico do banco (Alembic)
tests/            testes automatizados
```

## Decisões de projeto

- **`books` separado de `shelf_items`:** um guarda os dados da obra; o outro, a minha relação com ela.
- **Um livro em leitura por vez:** a regra é checada no service e garantida no banco por um índice único parcial.
- **Livro concluído não muda de status:** o histórico é preservado, e um item com sessões ou notas não pode ser apagado.
- **Dia de folga não quebra a sequência**, e o dia de hoje só conta contra ela depois que termina.
- **Falha na busca externa não trava o uso:** a API responde `503` e orienta o cadastro manual.

## Limitações e próximos passos

- Um único usuário, sem autenticação (próximo passo: JWT).
- Mudar a rotina recalcula a sequência passada com a regra nova.
- Releitura do mesmo livro ainda não é suportada.
- O banco pode ser trocado pela variável `DATABASE_URL`, mas só o SQLite foi testado.
