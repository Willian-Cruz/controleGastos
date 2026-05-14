from app.database.connection import get_connection
from app.services.transaction_services import add_transaction, list_transaction, update_transaction, delete_transaction
from app.utils.helpers import limpar_tela, validaFloat, validaInteiro, mostrarCategorias, pausa

def initialize_database():
    conn = get_connection()

    with open("./app/database/schema.sql", "r") as file:
        schema = file.read()

    conn.executescript(schema)
    
    conn.close()

    print("Banco inicializado com sucesso!")

def menu():
    print("""
        ==== FINTRACK ====
        1 - Adicionar uma transação
        2 - Listar transações
        3 - Atualizar uma transação
        4 - Remover uma trasação
        0 - Sair
    """)


def main():
    
    while True:
        
        limpar_tela()
        menu()
        
        opcao = input("\nEscolha uma das opções: ").strip()

        if opcao == "1":
            
            descricao = input("Descrição: ")
            valor = validaFloat("Valor: ")
            tipo = input("Tipo (entrada/saida): ")
            mostrarCategorias()
            categoria = input("\nCategoria: ")

            try:
                add_transaction(descricao, valor, tipo, categoria)
            
            except ValueError as error:
                print(f"Erro: {error}")

            pausa()

        elif opcao == "2":
            transacoes = list_transaction()

            for transacao in transacoes:
                print(f"""
            ID: {transacao[0]}
            Descrição: {transacao[1]}
            Valor: R${transacao[2]}
            Tipo: {transacao[3]}
            Categoria: {transacao[4]}
            Data: {transacao[5]}                    
                    """)
            pausa()

        elif opcao == "3":
            
            id_transacao = validaInteiro("ID da transação: ")
            nova_descricao = input("Nova descrição: ")
            update_transaction(id_transacao, nova_descricao)
            pausa()

        elif opcao == "4":
            id_transacao = validaInteiro("ID da transação: ")
            delete_transaction(id_transacao)
            pausa()
            
        elif opcao == "0":
            print("Saindo do sistema..")
            pausa()
            break

        else:
            print("Opção inválida!")
            pausa()


if __name__ == "__main__":
    main()