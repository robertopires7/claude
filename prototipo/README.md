# Protótipo da Fase 2

Gera o PDF de amostra a partir da planilha real do engenheiro, sem alterá-la.

- `leitor_planilha.py`: lê uma aba (colunas B a F e cabeçalho), na ordem e como está.
- `blocos.py`: agrupa as linhas em cartões de etapa só para o visual; textos e números não mudam.
- `modelo/relatorio.html`: modelo do PDF (A4, visual modernizado, paleta do SMIA, fonte provisória Inter).
- `gerar_amostra.py`: junta tudo com WeasyPrint.

```
pip install openpyxl weasyprint jinja2
python gerar_amostra.py PLANILHA.xlsx UALACE pasta_fotos logo.png saida.pdf
```

Nenhum dado de cliente (planilha, fotos, PDF) fica neste repositório.
