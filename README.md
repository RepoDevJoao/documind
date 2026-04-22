# 🧠 DocuMind - Plataforma de Análise Inteligente de Documentos

**DocuMind** é uma aplicação RAG (Retrieval-Augmented Generation) completa que permite fazer upload de documentos PDF e conversar com eles usando IA. O sistema extrai, indexa e responde perguntas baseadas exclusivamente no conteúdo dos documentos.

---

## 🎯 O que é RAG e por que isso importa?

**RAG = Retrieval-Augmented Generation**

Em vez de perguntar ao GPT algo que ele não sabe (e ele inventar), o DocuMind:

1. **Busca trechos relevantes** do documento (retrieval)
2. **Injeta esses trechos no prompt** (augmented)
3. **O modelo responde baseado NELES** (generation)

**Exemplo prático:**
- ❌ Sem RAG: "Desculpe, não tenho acesso a esse documento"
- ✅ Com RAG: "Segundo a cláusula 5.3 do documento, o prazo é 180 dias..."

---

## 🏗️ Arquitetura Técnica

### Stack Completa

**Backend:**
- FastAPI (async, REST API)
- PostgreSQL + pgvector (busca vetorial)
- SQLAlchemy + Alembic (ORM + migrations)
- Celery + Redis (processamento assíncrono)
- OpenAI API (embeddings + GPT-4o-mini)
- PyMuPDF (extração de PDF)

**Frontend:**
- React + Vite
- TailwindCSS
- React Query (state management)
- React Dropzone (upload)
- Server-Sent Events (streaming)

**Infraestrutura:**
- Docker + Docker Compose
- Railway (deploy)

---

## 🔄 Fluxo Completo do RAG

### 1. **Ingestão do Documento** (Background Job via Celery)

```
PDF Upload → Extração de Texto → Chunking → Embeddings → Armazenamento
```

**Detalhes técnicos:**
- `PyMuPDF` extrai texto por página
- Sistema de chunking com overlap (800 palavras, overlap de 150)
- Cada chunk vira um vetor de 1536 dimensões via `text-embedding-3-small`
- Vetores salvos no PostgreSQL com índice IVFFlat para busca rápida

**Código:** `backend/app/services/ingestion.py`

---

### 2. **Query e Retrieval** (Busca Vetorial)

```
Pergunta → Embedding da Pergunta → Similaridade Cosseno → Top 5 Chunks
```

**Detalhes técnicos:**
- Pergunta do usuário vira embedding
- pgvector calcula distância cosseno entre embedding da pergunta e todos os chunks
- Retorna os 5 chunks mais semanticamente similares

**Código:** `backend/app/services/retrieval.py`

```python
chunks = (
    db.query(Chunk)
    .filter(Chunk.document_id == document_id)
    .order_by(Chunk.embedding.cosine_distance(query_embedding))
    .limit(5)
    .all()
)
```

---

### 3. **Generation** (Resposta via GPT com Streaming)

```
Chunks Recuperados → Contexto Injetado → GPT Responde → Stream SSE
```

**Detalhes técnicos:**
- Chunks montados em um prompt estruturado
- System prompt instrui o modelo a responder APENAS com base no contexto
- Resposta streamada via Server-Sent Events (SSE)

**Código:** `backend/app/services/llm.py`

```python
messages = [
    {"role": "system", "content": SYSTEM_PROMPT},
    {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
]

stream = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=messages,
    stream=True,
)
```

---

## 🚀 Setup Local

### Pré-requisitos

- Docker e Docker Compose instalados
- Chave da API OpenAI

### 1. Clone e configure

```bash
git clone <repo-url>
cd documind
cp .env.example .env
```

### 2. Edite o `.env`

```bash
# Adicione sua chave da OpenAI
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxx

# As outras variáveis já estão configuradas
```

### 3. Suba os containers

```bash
docker-compose up --build
```

Aguarde os serviços subirem:
- Backend: http://localhost:8000
- Frontend: http://localhost:5173
- PostgreSQL: localhost:5432
- Redis: localhost:6379

### 4. Rode as migrations

```bash
docker-compose exec backend alembic upgrade head
```

### 5. Acesse a aplicação

Abra http://localhost:5173 no navegador.

---

## 📊 Estrutura de Banco de Dados

### Tabela `users`
- Autenticação JWT
- Relação 1:N com documentos

### Tabela `documents`
- Metadados do PDF (nome, tamanho, status)
- Status: `pending` → `processing` → `ready` / `error`
- Relação 1:N com chunks

### Tabela `chunks`
- Conteúdo textual do chunk
- **Coluna `embedding`**: Vector(1536) com índice IVFFlat
- Page number para citação de fontes

---

## 🧪 Como Testar

1. **Registre uma conta** em `/register`
2. **Faça upload de um PDF** (contratos, laudos, artigos)
3. **Aguarde o processamento** (status muda de "Processando" para "Pronto")
4. **Clique no documento** para abrir o chat
5. **Faça perguntas** como:
   - "Qual o prazo de entrega mencionado no documento?"
   - "Resuma as principais cláusulas"
   - "Quem são as partes envolvidas?"

---

## 🎨 Features Implementadas

✅ Autenticação JWT  
✅ Upload de PDFs com validação de tipo/tamanho  
✅ Processamento assíncrono via Celery  
✅ Chunking inteligente com overlap  
✅ Embeddings via OpenAI  
✅ Busca vetorial com pgvector  
✅ Chat com streaming SSE  
✅ UI responsiva com Tailwind  
✅ Indicadores de progresso em tempo real  
✅ Citação de páginas na resposta  

---

## 🔮 Próximos Passos (Roadmap)

- [ ] Comparação entre múltiplos documentos
- [ ] Extração automática de entidades (datas, valores, nomes)
- [ ] Geração de relatórios estruturados (JSON → PDF)
- [ ] Suporte a múltiplos formatos (DOCX, TXT, imagens com OCR)
- [ ] Reranking com Cohere ou modelos locais
- [ ] Deploy na Railway com CI/CD

---

## 📝 Licença

MIT

---

## 👤 Autor

João Victor  
GitHub: [@RepoDevJoao](https://github.com/RepoDevJoao)

---

**Desenvolvido como projeto de portfólio demonstrando domínio de:**
- Arquitetura RAG completa
- Integração com LLMs (OpenAI)
- Busca vetorial (pgvector)
- Processamento assíncrono (Celery)
- APIs REST modernas (FastAPI)
- Frontend React profissional