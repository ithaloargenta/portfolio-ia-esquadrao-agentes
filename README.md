# Esquadrão Multi-Agentes com LangGraph

> **Arquitetura de Colaboração entre LLMs Locais com Mitigação de VRAM**

---

## 🧭 O que é o Projeto?

Este projeto implementa um **Sistema Multi-Agente** utilizando grafos de estados para orquestrar a colaboração autônoma. O objetivo é superar o problema da complacência (*Sycophancy*), onde um único modelo tende a aprovar o próprio trabalho. A arquitetura separa as responsabilidades em dois papéis distintos, forçando um ciclo de crítica genuína:

1. **Agente Redator:** Constrói e refatora o conteúdo.
2. **Agente Revisor Crítico:** Inspeciona o resultado e exige correções rigorosas antes da aprovação final.

---

## 🛠️ Stack Utilizada

- **Linguagem:** Python 3.10 / 3.11
- **Orquestração:** LangGraph (State, Nodes, Conditional Edges)
- **Integração de LLM:** LangChain (`langchain-openai`)
- **Gerenciamento de Ambiente:** `python-dotenv` + `TypedDict` para tipagem estrita
- **Inferência (Servidor Local):** LM Studio expondo protocolo REST

---

## 💻 Topologia de Hardware e Restrição de VRAM

Arquitetura física desacoplada entre cliente e servidor, com regras estritas de gerenciamento de memória:

### 🔹 Nó de Inferência (Servidor Local - LM Studio)

- **Hardware:** GPU NVIDIA RTX 5060 (8GB VRAM)
- **Modelos Homologados:**
  - **Redator:** `meta-llama-3.1-8b-instruct` quantizado em `Q4_K_M`
  - **Revisor:** `qwen2.5-coder-7b-instruct` quantizado em `Q4_K_M`
- **Regra de Execução:** Devido ao teto de 8GB de VRAM, os modelos **não podem** ser carregados simultaneamente. A orquestração prevê pausas táticas (`input()`) para troca manual de contexto no servidor, garantindo inferência estritamente sequencial.

---

## 🏗️ Fluxo de Dados na Arquitetura (Grafo de Estados)

```text
[ Início: Definição do Tema ]
          │
          ▼
( Nó 1: Agente Redator / Llama-3.1 ) ◄────────┐
          │                                    │ (Aresta: Retorno para Correção)
          ▼                                    │
[ 🛑 PAUSA DE VRAM: TROCA DE MODELO ]          │
          │                                    │
          ▼                                    │
( Nó 2: Agente Revisor / Qwen2.5 ) ────────────┘
          │
          ▼ (Aresta: SQUAD_APROVADO_FINAL)
[ Fim: Rascunho Publicado ]
```

---

## 🚀 Como Executar

1. Inicie o servidor LM Studio na porta `1234` carregando o modelo `meta-llama-3.1-8b-instruct`.
2. Ative o ambiente virtual:

```bash
# Windows
.venv\Scripts\activate

# Linux/Mac
source .venv/bin/activate
```

3. Configure o arquivo `.env`:

```env
LM_STUDIO_URL=http://[IP_DO_SERVIDOR]:1234/v1
LM_STUDIO_API_KEY=lm-studio
```

4. Execute a orquestração e obedeça aos prompts de troca de modelo no terminal:

```bash
python esquadrao.py
```

---

## ⚠️ Erros Conhecidos e Mitigação

- **Falso Positivo de Aprovação (Sycophancy):** O Revisor avalia e aprova prematuramente o texto na primeira leitura. **Mitigação:** Uso de regra dinâmica baseada na `rodada` atual do estado, aplicando um Hard-Lock na primeira iteração e exigindo um Token Exclusivo (`SQUAD_APROVADO_FINAL`) nas seguintes.

- **Estouro de VRAM (OOM):** Tentar carregar os dois LLMs simultaneamente. **Mitigação:** Isolamento de inferência via código, pausando o LangGraph até a troca de contexto ser confirmada pelo usuário.

- **Explosão do Contexto (Context Bloat):** Acúmulo de críticas ultrapassando a janela de tokens nas rodadas avançadas. **Mitigação:** Prompts objetivos e limitação de escape imposta pela aresta condicional (máximo de 4 rodadas).