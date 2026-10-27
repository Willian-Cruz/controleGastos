from decimal import Decimal, InvalidOperation


CATEGORIAS = {
    "Alimentacao": "Alimentação",
    "Transporte": "Transporte",
    "Saude": "Saúde",
    "Educacao": "Educação",
    "Lazer": "Lazer",
    "Trabalho": "Trabalho",
    "Outros": "Outros",
}

TIPOS = {
    "saida": "Despesa",
    "entrada": "Receita",
}


def converter_valor(valor) -> Decimal:
    try:
        convertido = Decimal(str(valor)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError, TypeError) as error:
        raise ValueError("Informe um valor válido.") from error

    if not convertido.is_finite() or convertido <= 0:
        raise ValueError("O valor deve ser maior que zero.")
    return convertido


def formatar_brl(valor) -> str:
    numero = Decimal(str(valor or 0)).quantize(Decimal("0.01"))
    formatado = f"{numero:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatado}"


def rotulo_categoria(categoria: str) -> str:
    return CATEGORIAS.get(categoria, categoria)


def rotulo_tipo(tipo: str) -> str:
    return TIPOS.get(tipo, tipo)