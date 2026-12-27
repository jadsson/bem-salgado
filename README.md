# Bem Salgado v3

## Instalação (Windows)
1. Extraia o ZIP em uma nova pasta. NÃO substitua a versão antiga antes de testar.
2. Para reaproveitar cadastros, faça BACKUP do `lanchonete.db` anterior e copie o banco (não o original) para esta pasta com os programas desligados.
3. No PowerShell nesta pasta, execute `npm.cmd install`.
4. Confirme que `python --version` funciona.
5. Abra um terminal e execute `python backend.py`.
6. Em outro terminal na mesma pasta execute `npm.cmd run dev`.
7. Abra `http://127.0.0.1:5173`.

Nas próximas vezes, após instalar as dependências, você pode usar `INICIAR_BEM_SALGADO.bat`.

## Mudanças desta versão
- Estoque > Produtos e Estoque > Ingredientes são seções separadas.
- Cadastro de produto com toggle **Contém ingredientes**. Se desativado, o botão de receita não aparece. Desativar a opção em produto existente apaga sua ficha técnica.
- Venda verifica apenas o saldo de **produtos prontos** e baixa apenas esse saldo.
- Ingredientes não são consumidos automaticamente por vendas.
- Nova tabela `movimentos_produto` controla entradas e saídas de unidades prontas.
- Interface Bem Salgado com logo, paleta quente e menu mais alto.

## Atenção ao migrar
- Os saldos de produtos prontos começam em ZERO, inclusive para produtos já existentes. Faça uma entrada inicial em Estoque > Produtos antes de vender.
- Produtos antigos recebem inicialmente **Contém ingredientes = ligado**, preservando suas receitas. Desative nos produtos que não usam ingredientes.
- Vendas antigas não são reprocessadas nem alteram o novo estoque de produtos prontos.
- Para produtos sem ingredientes, o custo registrado da venda é zero nesta versão. É necessário implementar custo de compra para uma margem real desses itens.
- Uso local, sem autenticação ou emissão fiscal. Não exponha o servidor à internet. Faça backups com o sistema desligado.
