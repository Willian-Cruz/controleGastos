from app.database.connection import get_connection
from app.utils.helpers import validacaoTipoTransacao, validacaoCategoria, validacaoValor, validacaoDescricao

# CREATE
def add_transaction(descricao, valor, tipo, categoria):
    
    validacaoTipoTransacao(tipo)
    validacaoCategoria(categoria)
    validacaoValor(valor)
    validacaoDescricao(descricao)
    
    conn = get_connection()
    cursor = conn.cursor()

    query = """
    INSERT INTO transacoes(descricao, valor, tipo, categoria)
    VALUES (?, ?, ?, ?)
    """

    cursor.execute(
        query,(descricao, valor, tipo, categoria)
    )

    conn.commit()
    conn.close()

    print("Transação adicionada com sucesso!")

# READ
def list_transaction():
    conn = get_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM transacoes"

    cursor.execute(query)

    transactions = cursor.fetchall()

    conn.close()

    return transactions

# UPDATE
def update_transaction(id, novaDescricao):
    
    conn = get_connection()
    cursor = conn.cursor()

    query = """
    UPDATE transacoes
    SET descricao = ?
    WHERE id = ?
    """

    cursor.execute(query,(novaDescricao, id))

    conn.commit()

    conn.close()

    print("Transação atualizada com sucesso!")

# DELETE
def delete_transaction(id):
    conn = get_connection()
    cursor = conn.cursor()

    query = "DELETE FROM transacoes WHERE id = ?"

    cursor.execute(query, (id,))

    conn.commit()
    conn.close()

    print("Transação removida com sucesso!")