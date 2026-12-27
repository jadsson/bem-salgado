"""Atualiza Bem Salgado v3 para v4, sem modificar o banco diretamente.
Coloque este arquivo ao lado de backend.py e da pasta src e execute:
    python atualizar_bem_salgado_v4.py
"""
from pathlib import Path
from datetime import datetime
import shutil,sys

ROOT=Path(__file__).resolve().parent
backend=ROOT/'backend.py'
frontend=ROOT/'src'/'App.jsx'
if not backend.exists() or not frontend.exists():
    print('ERRO: coloque este arquivo na pasta do projeto Bem Salgado, junto ao backend.py e src/App.jsx.')
    sys.exit(1)

b=backend.read_text(encoding='utf-8')
f=frontend.read_text(encoding='utf-8')
if 'custo_manual' in b and 'Custo manual (R$)' in f:
    print('Esta atualização já está instalada. Nenhuma alteração necessária.')
    sys.exit(0)
if 'custo_manual' in b or 'Custo manual (R$)' in f:
    print('Atualização parcial detectada. Nenhum arquivo foi alterado. Restaure o backup antes de tentar novamente.')
    sys.exit(1)

changes_b=[
 ("add('produtos','estoque_minimo','INTEGER NOT NULL DEFAULT 5')",
  "add('produtos','estoque_minimo','INTEGER NOT NULL DEFAULT 5')\n  add('produtos','custo_manual','REAL NOT NULL DEFAULT 0')"),
 ("COALESCE((SELECT SUM(r.quantidade*i.preco_unitario) FROM receita r JOIN ingredientes i ON i.id=r.ingrediente_id WHERE r.produto_id=p.id),0) custo",
  "CASE WHEN p.contem_ingredientes=1 THEN COALESCE((SELECT SUM(r.quantidade*i.preco_unitario) FROM receita r JOIN ingredientes i ON i.id=r.ingrediente_id WHERE r.produto_id=p.id),0) ELSE COALESCE(p.custo_manual,0) END custo"),
 ("contains=1 if d.get('contem_ingredientes') else 0;minimum=num(d.get('estoque_minimo',5),integer=True)",
  "contains=1 if d.get('contem_ingredientes') else 0;minimum=num(d.get('estoque_minimo',5),integer=True);manual=num(d.get('custo_manual',0)) if not contains else 0"),
 ("UPDATE produtos SET nome=?,preco_venda=?,contem_ingredientes=?,estoque_minimo=? WHERE id=?',(name,price,contains,minimum,i)",
  "UPDATE produtos SET nome=?,preco_venda=?,contem_ingredientes=?,estoque_minimo=?,custo_manual=? WHERE id=?',(name,price,contains,minimum,manual,i)"),
 ("INSERT INTO produtos(nome,preco_venda,contem_ingredientes,estoque_minimo) VALUES(?,?,?,?)',(name,price,contains,minimum)",
  "INSERT INTO produtos(nome,preco_venda,contem_ingredientes,estoque_minimo,custo_manual) VALUES(?,?,?,?,?)',(name,price,contains,minimum,manual)"),
 ("SELECT preco_venda,contem_ingredientes FROM produtos WHERE id=?",
  "SELECT preco_venda,contem_ingredientes,custo_manual FROM produtos WHERE id=?"),
 ("if p['contem_ingredientes'] else 0",
  "if p['contem_ingredientes'] else p['custo_manual']"),
]
changes_f=[
 ("<th>Custo da receita</th>","<th>Custo</th>"),
 ("{p.contem_ingredientes?'Contém ingredientes':'Sem ingredientes'}", "{p.contem_ingredientes?'Autoral':'Terceirizado'}"),
 ("{p.contem_ingredientes?fmt(p.custo):'—'}", "{fmt(p.custo)}"),
 ("{toggle}{!form.contem_ingredientes&&<p className=\"hint\">Sem ingredientes: a opção de receita não será exibida.</p>}",
  "{toggle}{!form.contem_ingredientes&&<>{field('custo_manual','Custo manual (R$)','number')}<p className=\"hint\">Produto terceirizado: informe o custo de compra por unidade. A opção de receita não será exibida.</p></>}"),
]

def apply(content,changes,name):
    for old,new in changes:
        count=content.count(old)
        if count!=1:
            raise RuntimeError(f'{name}: esperado 1 trecho, encontrado {count}: {old[:90]}')
        content=content.replace(old,new)
    return content

try:
    nb=apply(b,changes_b,'backend.py')
    nf=apply(f,changes_f,'App.jsx')
except RuntimeError as e:
    print('Não foi possível aplicar a atualização com segurança:',e)
    sys.exit(1)

stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
for file in (backend,frontend):
    shutil.copy2(file,file.with_name(file.name+'.backup_'+stamp))
backend.write_text(nb,encoding='utf-8')
frontend.write_text(nf,encoding='utf-8')
print('Bem Salgado v4 atualizado com sucesso!')
print('Agora: reinicie python backend.py e npm.cmd run dev.')
print('O banco de dados receberá a coluna custo_manual automaticamente na inicialização.')
print('Faça backup do lanchonete.db antes de abrir a versão atualizada.')
