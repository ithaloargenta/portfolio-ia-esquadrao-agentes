import os
from typing import TypedDict
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END

load_dotenv()

# Instanciação do Agente Redator (Meta-Llama-3.1-8B-Instruct)
# Temperature em 0.7 para permitir alguma criatividade na elaboração do texto
llm_redator = ChatOpenAI(
    base_url=os.getenv("LM_STUDIO_URL"),
    api_key=os.getenv("LM_STUDIO_API_KEY"),
    model="meta-llama-3.1-8b-instruct",
    temperature=0.7
)

# 1. STATE: A prancheta de dados compartilhada entre o Esquadrão
class SquadState(TypedDict):
    tema: str
    rascunho: str
    critica: str
    aprovado: bool
    rodada: int

# 2. NÓ DE TRABALHO: Agente Redator
def agente_redator(state: SquadState) -> SquadState:
    """Nó responsável por criar ou corrigir o conteúdo com base no tema e críticas."""
    
    # Na primeira rodada, não há crítica. O .get previne erros de chave ausente.
    critica_anterior = state.get('critica', 'nenhuma')
    
    prompt = (
        f"Escreva ou corrija um artigo técnico sobre {state['tema']}. "
        f"Crítica anterior para incorporar: {critica_anterior}"
    )
    
    print(f"\n[Agente Redator] Escrevendo rascunho (Rodada {state.get('rodada', 0)})...")
    resposta = llm_redator.invoke(prompt)
    
    state["rascunho"] = resposta.content
    return state
# Instanciação do Agente Revisor Crítico (Qwen2.5-Coder-7B-Instruct)
# Temperature baixa (0.2) para evitar complacência e forçar rigor técnico na avaliação
llm_revisor = ChatOpenAI(
    base_url=os.getenv("LM_STUDIO_URL"),
    api_key=os.getenv("LM_STUDIO_API_KEY"),
    model="qwen2.5-coder-7b-instruct",
    temperature=0.2
)

# 3. NÓ DE TRABALHO: Agente Revisor Crítico
def agente_revisor(state: SquadState) -> SquadState:
    """Nó responsável por inspecionar o rascunho e apontar defeitos estruturais ou técnicos."""
    
    print("\n" + "="*50)
    print("🛑 [GARGALO DE VRAM] - TROCA DE CONTEXTO NECESSÁRIA")
    print("Vá ao LM Studio:")
    print("1. Ejete o modelo Meta-Llama-3.1-8B")
    print("2. Carregue o modelo Qwen2.5-Coder-7B")
    input("Pressione [ENTER] no terminal quando o Qwen estiver pronto...")
    print("="*50 + "\n")
    
    rodada_atual = state.get("rodada", 0)
    
    # 1. Regra dinâmica com Token Exclusivo
    if rodada_atual == 0:
        regra_aprovacao = "REGRA ABSOLUTA: Aponte defeitos estruturais no texto. Você NÃO PODE aprovar nesta rodada."
    else:
        regra_aprovacao = "Se o texto estiver perfeito, responda APENAS com a palavra-chave exata 'SQUAD_APROVADO_FINAL'. Caso contrário, continue apontando erros."

    prompt = (
        f"Você é um revisor técnico sênior extremamente rigoroso. Avalie criticamente o texto abaixo.\n"
        f"{regra_aprovacao}\n\n"
        f"TEXTO A AVALIAR:\n{state['rascunho']}"
    )
    
    print(f"[Agente Revisor] Lendo e inspecionando o rascunho (Analisando Rodada {rodada_atual})...")
    resposta = llm_revisor.invoke(prompt)
    
    state["critica"] = resposta.content
    
    # 2. Hard-Lock Programático e Verificação Segura
    if rodada_atual == 0:
        # Na rodada 0, é matematicamente impossível ser aprovado, independente do que o LLM diga.
        state["aprovado"] = False
    else:
        # A partir da rodada 1, exigimos o token exclusivo para aprovação
        state["aprovado"] = "squad_aprovado_final" in resposta.content.lower()
    
    state["rodada"] = rodada_atual + 1 
    
    print(f"[Resultado da Revisão] Aprovado: {state['aprovado']} | Rodada Finalizada: {state['rodada']}")
    
    # Pausa para voltar ao Redator caso não seja aprovado
    if not state["aprovado"]:
        print("\n" + "="*50)
        print("🛑 [GARGALO DE VRAM] - RETORNO AO REDATOR")
        print("Vá ao LM Studio:")
        print("1. Ejete o modelo Qwen2.5-Coder")
        print("2. Carregue novamente o modelo Meta-Llama-3.1-8B")
        input("Pressione [ENTER] no terminal quando o Llama estiver pronto...")
        print("="*50 + "\n")
        
    return state

# 4. ARESTA CONDICIONAL: Lógica de roteamento
def decidir(state: SquadState) -> str:
    """Decide se o ciclo se encerra ou se volta para o Redator (Retry)."""
    # Condição de escape: Aprovado ou limite de 4 rodadas estourado
    if state["aprovado"] or state["rodada"] >= 4:
        return "fim"
    return "revisar"

# 5. MONTAGEM DO GRAFO MULTI-AGENTE
grafo = StateGraph(SquadState)

# Adiciona os trabalhadores
grafo.add_node("redator", agente_redator)
grafo.add_node("revisor", agente_revisor)

# Define o fluxo
grafo.set_entry_point("redator")
grafo.add_edge("redator", "revisor")

grafo.add_conditional_edges(
    "revisor",
    decidir,
    {
        "revisar": "redator",
        "fim": END
    }
)

app = grafo.compile()

# 6. BLOCO DE EXECUÇÃO
if __name__ == "__main__":
    estado_inicial = {
        "tema": "Escreva ESTRITAMENTE UMA ÚNICA FRASE com no máximo 100 palavras sobre a diferença entre concorrência e paralelismo.",
        "rascunho": "",
        "critica": "",
        "aprovado": False,
        "rodada": 0
    }
    
    print("\n[INICIANDO ORQUESTRAÇÃO DO ESQUADRÃO MULTI-AGENTES]")
    
    # O parâmetro recursion_limit protege o LangGraph de estourar a pilha 
    # caso as arestas condicionais falhem e gerem um loop infinito
    final_state = app.invoke(estado_inicial, {"recursion_limit": 10})
    
    print("\n" + "#"*60)
    print(f"✅ [TEXTO FINAL PUBLICADO - APÓS {final_state['rodada']} RODADAS DE REVISÃO]")
    print("#"*60)
    print(final_state['rascunho'])