from datetime import datetime
from fastapi import FastAPI, HTTPException, Response

app = FastAPI()

db_fila = []
id_contador = 1


def recalcular_posicoes():
    nao_atendidos = []
    for cliente in db_fila:
        if not cliente["atendido"]:
            nao_atendidos.append(cliente)

    prioritarios = []
    normais = []
    for cliente in nao_atendidos:
        if cliente["tipo"] == "P":
            prioritarios.append(cliente)
        elif cliente["tipo"] == "N":
            normais.append(cliente)

    ordenados = prioritarios + normais
    posicao_atual = 1
    for cliente in ordenados:
        cliente["posicao"] = posicao_atual
        posicao_atual += 1


@app.get("/")
def raiz():
    return {"mensagem": "API da Fila de Atendimento está funcionando! Acesse /docs para testar."}


@app.get("/fila")
def listar_fila():
    nao_atendidos = []
    for cliente in db_fila:
        if not cliente["atendido"]:
            nao_atendidos.append(cliente)

    # Ordena pela posição atual na fila
    nao_atendidos.sort(key=lambda c: c["posicao"])

    if len(nao_atendidos) == 0:
        return {}

    resultado = []
    for cliente in nao_atendidos:
        resultado.append({
            "posicao": cliente["posicao"],
            "nome": cliente["nome"],
            "data_chegada": cliente["data_chegada"],
            "atendido": cliente["atendido"]
        })
    return resultado


@app.get("/fila/{id}")
def buscar_cliente(id: int, response: Response):
    for cliente in db_fila:
        if not cliente["atendido"] and cliente["posicao"] == id:
            return {
                "posicao": cliente["posicao"],
                "nome": cliente["nome"],
                "data_chegada": cliente["data_chegada"]
            }

    response.status_code = 404
    return {"mensagem": f"Não existe cliente na posição {id} da fila."}


@app.post("/fila")
def adicionar_cliente(nome: str, tipo: str):
    global id_contador

    nome_limpo = nome.strip()
    if len(nome_limpo) == 0 or len(nome_limpo) > 20:
        raise HTTPException(
            status_code=400,
            detail="O nome é obrigatório e deve ter no máximo 20 caracteres."
        )

    if len(tipo) != 1 or tipo not in ["N", "P"]:
        raise HTTPException(
            status_code=400,
            detail="O tipo de atendimento deve ter 1 caractere: 'N' ou 'P'."
        )

    novo_cliente = {
        "id": id_contador,
        "posicao": 0,
        "nome": nome_limpo,
        "tipo": tipo,
        "data_chegada": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "atendido": False
    }
    id_contador += 1
    db_fila.append(novo_cliente)

    recalcular_posicoes()

    return {
        "posicao": novo_cliente["posicao"],
        "nome": novo_cliente["nome"],
        "tipo": novo_cliente["tipo"],
        "data_chegada": novo_cliente["data_chegada"],
        "atendido": novo_cliente["atendido"]
    }


@app.put("/fila")
def avancar_fila():
    cliente_chamado = None

    for cliente in db_fila:
        if not cliente["atendido"] and cliente["posicao"] == 1:
            cliente["posicao"] = 0
            cliente["atendido"] = True
            cliente_chamado = cliente
            break

    if cliente_chamado is None:
        return {"mensagem": "Não há clientes na fila para avançar."}

    for cliente in db_fila:
        if not cliente["atendido"] and cliente["posicao"] > 1:
            cliente["posicao"] -= 1

    return {
        "mensagem": f"Cliente {cliente_chamado['nome']} (posição 1) movido para posição 0 e marcado como atendido."
    }


@app.delete("/fila/{id}")
def remover_cliente(id: int, response: Response):
    for i in range(len(db_fila)):
        cliente = db_fila[i]
        if not cliente["atendido"] and cliente["posicao"] == id:
            removido = db_fila.pop(i)
            recalcular_posicoes()
            return {
                "mensagem": f"Cliente '{removido['nome']}' da posição {id} removido com sucesso."
            }

    response.status_code = 404
    return {"mensagem": f"Cliente não encontrado na posição {id} da fila."}
