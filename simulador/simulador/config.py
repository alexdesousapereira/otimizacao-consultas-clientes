"""Parâmetros padrão do simulador."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date

# perfil: (participação na base, probabilidade de comprar em um mês ativo)
PERFIS: dict[str, tuple[float, float]] = {
    "fiel": (0.25, 0.95),       # compra quase todo mês -> RECORRENTE
    "regular": (0.30, 0.60),    # compra com frequência -> ATIVO
    "ocasional": (0.25, 0.20),  # some e volta -> REATIVADO / PERDIDO
    "churn": (0.10, 0.85),      # compra bem até um mês e para -> PERDIDO
    "novo": (0.10, 0.85),       # começa a comprar no meio do período -> NOVO
}

UFS = ["SP", "RJ", "MG", "PR", "SC", "RS", "BA", "PE", "CE", "GO", "DF", "ES", "MT", "MS", "PA", "AM"]
PESO_UF = [30, 12, 11, 7, 5, 6, 5, 4, 4, 3, 3, 2, 2, 2, 2, 2]
SEGMENTOS = ["Varejo", "Atacado", "Distribuidor", "Indústria", "Serviços"]
CATEGORIAS = ["Alimentos", "Bebidas", "Limpeza", "Higiene", "Papelaria", "Utilidades", "Eletro", "Pet"]
NOMES = ["Mercado", "Comercial", "Distribuidora", "Atacadão", "Empório", "Casa", "Loja", "Supermercado",
         "Depósito", "Armazém"]
SOBRENOMES = ["Silva", "Souza", "Oliveira", "Pereira", "Costa", "Almeida", "Ferreira", "Rodrigues",
              "Gomes", "Martins", "Araújo", "Barbosa", "Ribeiro", "Carvalho", "Lima", "Rocha"]


@dataclass
class ParametrosCarga:
    linhas: int = 50_000_000          # alvo de itens de nota (tabela nf)
    clientes: int = 200_000
    produtos: int = 5_000
    meses: int = 36
    fim: date = field(default_factory=lambda: date(2026, 11, 29))
    seed: int = 42
    taxa_devolucao: float = 0.05      # ~5% dos itens são devolvidos
    itens_por_nf: float = 4.0         # itens por nota = 1 + Poisson(itens_por_nf)
    nfs_extra_por_mes: float = 0.0    # calibrado na carga: notas por cliente-mês = 1 + Poisson(x)

    @property
    def inicio(self) -> date:
        """1º dia do mês que inicia a janela de `meses` meses terminando no mês de `fim`."""
        total = self.fim.year * 12 + (self.fim.month - 1) - (self.meses - 1)
        return date(total // 12, total % 12 + 1, 1)

    def to_json(self) -> dict:
        d = asdict(self)
        d["fim"] = self.fim.isoformat()
        return d

    @classmethod
    def from_json(cls, d: dict) -> "ParametrosCarga":
        d = dict(d)
        d["fim"] = date.fromisoformat(d["fim"])
        return cls(**d)
