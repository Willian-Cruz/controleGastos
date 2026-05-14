import os
VALID_TRANSACTION_TYPES = ["entrada", "saida"]

VALID_CATEGORIES = [
    "Alimentacao",
    "Transporte",
    "Saude",
    "Educacao",
    "Lazer",
    "Trabalho",
    "Outros"
]

def validacaoTipoTransacao(tipoTransacao):

    if tipoTransacao not in VALID_TRANSACTION_TYPES:
        raise ValueError(f"Tipo inválido. Use apenas {VALID_TRANSACTION_TYPES}")
    
def validacaoValor(valor):
    if valor <= 0:
        raise ValueError("O valor deve ser maior que zero")
    
def validacaoCategoria(categoria):

    if categoria not in VALID_CATEGORIES:
        raise ValueError(f"Categoria inválida! Categorias permitidas:{VALID_CATEGORIES}")
    
def validacaoDescricao(descricao):
    if not descricao.strip():
        raise ValueError("Descrição não pode ser vazia.")
    
def validaFloat(mensagem):
    
    while True:
        
        try:
            
            valor = input(mensagem)
            valor = valor.replace(",", ".")
            return float(valor)
        
        except:
    
            print("Digite um número válido.")

def validaInteiro(mensagem):

    while True:

        try:

            return int(input(mensagem))

        except ValueError:

            print("Digite um número inteiro válido.")

def mostrarCategorias():
    
    print("\nCategorias disponíveis:\n")

    for categoria in VALID_CATEGORIES:
        print(f"- {categoria}")

def pausa():
    
    input("\nPressione ENTER para continuar...")

def limpar_tela():
    os.system("cls")