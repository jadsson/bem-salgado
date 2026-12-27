"""Bem Salgado: API local, banco SQLite, estoque de produtos prontos."""
import json, math, os, sqlite3
from pathlib import Path
from datetime import datetime,date
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parent
DB=Path(os.environ.get('BEM_SALGADO_DB',ROOT/'lanchonete.db'))

def db():
 c=sqlite3.connect(DB,timeout=15);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON');return c

def init():
 with db() as c:
  c.executescript('''
  CREATE TABLE IF NOT EXISTS ingredientes(id INTEGER PRIMARY KEY AUTOINCREMENT,nome TEXT UNIQUE,unidade TEXT,preco_unitario REAL);
  CREATE TABLE IF NOT EXISTS produtos(id INTEGER PRIMARY KEY AUTOINCREMENT,nome TEXT UNIQUE,preco_venda REAL);
  CREATE TABLE IF NOT EXISTS receita(id INTEGER PRIMARY KEY AUTOINCREMENT,produto_id INTEGER,ingrediente_id INTEGER,quantidade REAL,FOREIGN KEY(produto_id) REFERENCES produtos(id),FOREIGN KEY(ingrediente_id) REFERENCES ingredientes(id));
  CREATE TABLE IF NOT EXISTS vendas(id INTEGER PRIMARY KEY AUTOINCREMENT,produto_id INTEGER,quantidade INTEGER,data TEXT,valor_total REAL,FOREIGN KEY(produto_id) REFERENCES produtos(id));
  CREATE TABLE IF NOT EXISTS gastos(id INTEGER PRIMARY KEY AUTOINCREMENT,descricao TEXT,valor REAL,data TEXT);
  CREATE TABLE IF NOT EXISTS movimentos_estoque(id INTEGER PRIMARY KEY AUTOINCREMENT,ingrediente_id INTEGER,quantidade REAL,data TEXT,motivo TEXT,FOREIGN KEY(ingrediente_id) REFERENCES ingredientes(id));
  CREATE TABLE IF NOT EXISTS movimentos_produto(id INTEGER PRIMARY KEY AUTOINCREMENT,produto_id INTEGER NOT NULL REFERENCES produtos(id),quantidade INTEGER NOT NULL,data TEXT NOT NULL,motivo TEXT NOT NULL);
  ''')
  def add(table,col,definition):
   if col not in {r['name'] for r in c.execute(f'PRAGMA table_info({table})')}:c.execute(f'ALTER TABLE {table} ADD COLUMN {col} {definition}')
  add('produtos','contem_ingredientes','INTEGER NOT NULL DEFAULT 1')
  add('produtos','estoque_minimo','INTEGER NOT NULL DEFAULT 5')
  add('produtos','custo_manual','REAL NOT NULL DEFAULT 0')
  add('vendas','custo_total','REAL')
  add('ingredientes','estoque_minimo','REAL NOT NULL DEFAULT 0')
  c.execute('CREATE INDEX IF NOT EXISTS ix_mov_prod ON movimentos_produto(produto_id)')
  c.execute('CREATE INDEX IF NOT EXISTS ix_mov_ing ON movimentos_estoque(ingrediente_id)')

def records(c,q,args=()):return [dict(r) for r in c.execute(q,args).fetchall()]
def stamp():return datetime.now().strftime('%Y-%m-%d %H:%M:%S')
def num(v,positive=False,integer=False):
 try:
  n=float(v)
  if not math.isfinite(n) or n<0 or n>1e10 or (positive and n<=0) or (integer and not n.is_integer()):raise ValueError
  return int(n) if integer else round(n,6)
 except (ValueError,TypeError):raise ValueError('Número inválido. Confira quantidade e valores.')
def signed(v,integer=False):
 try:
  n=float(v)
  if not math.isfinite(n) or not 0<abs(n)<1e10 or (integer and not n.is_integer()):raise ValueError
  return int(n) if integer else round(n,6)
 except (ValueError,TypeError):raise ValueError('Informe uma quantidade diferente de zero.')
def txt(v,label):
 s=str(v or '').strip()
 if not 1<=len(s)<=120:raise ValueError(f'{label}: informe entre 1 e 120 caracteres.')
 return s

def state(c):
 return dict(
  products=records(c,'''SELECT p.*,COALESCE((SELECT SUM(m.quantidade) FROM movimentos_produto m WHERE m.produto_id=p.id),0) estoque,
    CASE WHEN p.contem_ingredientes=1 THEN COALESCE((SELECT SUM(r.quantidade*i.preco_unitario) FROM receita r JOIN ingredientes i ON i.id=r.ingrediente_id WHERE r.produto_id=p.id),0) ELSE COALESCE(p.custo_manual,0) END custo
    FROM produtos p ORDER BY nome'''),
  ingredients=records(c,'''SELECT i.*,COALESCE((SELECT SUM(m.quantidade) FROM movimentos_estoque m WHERE m.ingrediente_id=i.id),0) estoque FROM ingredientes i ORDER BY nome'''),
  recipes=records(c,'SELECT produto_id,ingrediente_id,quantidade FROM receita ORDER BY produto_id'),
  sales=records(c,'SELECT v.*,p.nome produto FROM vendas v LEFT JOIN produtos p ON p.id=v.produto_id ORDER BY v.id DESC'),
  expenses=records(c,'SELECT * FROM gastos ORDER BY id DESC'))

def mutate(c,route,d,delete=False):
 if delete:
  if route=='products':
   i=int(d['id'])
   if c.execute('SELECT 1 FROM vendas WHERE produto_id=? LIMIT 1',(i,)).fetchone():raise ValueError('Produto com vendas registradas não pode ser excluído.')
   c.execute('DELETE FROM receita WHERE produto_id=?',(i,));c.execute('DELETE FROM movimentos_produto WHERE produto_id=?',(i,));c.execute('DELETE FROM produtos WHERE id=?',(i,))
  elif route=='ingredients':c.execute('DELETE FROM ingredientes WHERE id=?',(int(d['id']),))
  elif route=='expenses':c.execute('DELETE FROM gastos WHERE id=?',(int(d['id']),))
  elif route=='recipe':c.execute('DELETE FROM receita WHERE produto_id=? AND ingrediente_id=?',(int(d['produto_id']),int(d['ingrediente_id'])))
  else:raise ValueError('Exclusão não permitida.')
  return
 if route=='products':
  name=txt(d.get('nome'),'Nome');price=num(d.get('preco_venda'));contains=1 if d.get('contem_ingredientes') else 0;minimum=num(d.get('estoque_minimo',5),integer=True);manual=num(d.get('custo_manual',0)) if not contains else 0
  if d.get('id'):
   i=int(d['id']);c.execute('UPDATE produtos SET nome=?,preco_venda=?,contem_ingredientes=?,estoque_minimo=?,custo_manual=? WHERE id=?',(name,price,contains,minimum,manual,i))
   if not contains:c.execute('DELETE FROM receita WHERE produto_id=?',(i,))
  else:c.execute('INSERT INTO produtos(nome,preco_venda,contem_ingredientes,estoque_minimo,custo_manual) VALUES(?,?,?,?,?)',(name,price,contains,minimum,manual))
 elif route=='ingredients':
  name=txt(d.get('nome'),'Nome');unit=txt(d.get('unidade'),'Unidade');price=num(d.get('preco_unitario'));minimum=num(d.get('estoque_minimo',0))
  if d.get('id'):c.execute('UPDATE ingredientes SET nome=?,unidade=?,preco_unitario=?,estoque_minimo=? WHERE id=?',(name,unit,price,minimum,int(d['id'])))
  else:c.execute('INSERT INTO ingredientes(nome,unidade,preco_unitario,estoque_minimo) VALUES(?,?,?,?)',(name,unit,price,minimum))
 elif route=='product-stock':
  pid=int(d['produto_id']);qty=signed(d.get('quantidade'),integer=True)
  row=c.execute('SELECT COALESCE(SUM(quantidade),0) saldo FROM movimentos_produto WHERE produto_id=?',(pid,)).fetchone()
  if row['saldo']+qty<0:raise ValueError('Saldo de produtos prontos insuficiente.')
  c.execute('INSERT INTO movimentos_produto(produto_id,quantidade,data,motivo) VALUES(?,?,?,?)',(pid,qty,stamp(),txt(d.get('motivo') or 'Ajuste','Motivo')))
 elif route=='ingredient-stock':
  iid=int(d['ingrediente_id']);qty=signed(d.get('quantidade'))
  row=c.execute('SELECT COALESCE(SUM(quantidade),0) saldo FROM movimentos_estoque WHERE ingrediente_id=?',(iid,)).fetchone()
  if row['saldo']+qty < -1e-7:raise ValueError('Saldo de ingredientes insuficiente.')
  c.execute('INSERT INTO movimentos_estoque(ingrediente_id,quantidade,data,motivo) VALUES(?,?,?,?)',(iid,qty,stamp(),txt(d.get('motivo') or 'Ajuste','Motivo')))
 elif route=='recipe':
  pid=int(d['produto_id']);iid=int(d['ingrediente_id']);qty=num(d['quantidade'],positive=True)
  p=c.execute('SELECT contem_ingredientes FROM produtos WHERE id=?',(pid,)).fetchone()
  if not p or not p['contem_ingredientes']:raise ValueError('Este produto não utiliza ingredientes.')
  c.execute('DELETE FROM receita WHERE produto_id=? AND ingrediente_id=?',(pid,iid))
  c.execute('INSERT INTO receita(produto_id,ingrediente_id,quantidade) VALUES(?,?,?)',(pid,iid,qty))
 elif route=='expenses':
  desc=txt(d.get('descricao'),'Descrição');value=num(d.get('valor'));day=str(d.get('data') or date.today().isoformat());date.fromisoformat(day)
  if d.get('id'):c.execute('UPDATE gastos SET descricao=?,valor=?,data=? WHERE id=?',(desc,value,day,int(d['id'])))
  else:c.execute('INSERT INTO gastos(descricao,valor,data) VALUES(?,?,?)',(desc,value,day))
 elif route=='sales':
  items=d.get('items')
  if not isinstance(items,list) or not items or len(items)>100:raise ValueError('Informe os itens da venda.')
  merged={}
  for item in items:
   pid=int(item['produto_id']);qty=num(item['quantidade'],positive=True,integer=True);merged[pid]=merged.get(pid,0)+qty
  prepared=[]
  for pid,qty in merged.items():
   p=c.execute('SELECT preco_venda,contem_ingredientes,custo_manual FROM produtos WHERE id=?',(pid,)).fetchone()
   if not p:raise ValueError('Produto não encontrado.')
   saldo=c.execute('SELECT COALESCE(SUM(quantidade),0) FROM movimentos_produto WHERE produto_id=?',(pid,)).fetchone()[0]
   if saldo<qty:raise ValueError(f'Estoque de produtos prontos insuficiente para o produto #{pid}. Disponível: {saldo}.')
   cost=c.execute('SELECT COALESCE(SUM(r.quantidade*i.preco_unitario),0) FROM receita r JOIN ingredientes i ON i.id=r.ingrediente_id WHERE r.produto_id=?',(pid,)).fetchone()[0] if p['contem_ingredientes'] else p['custo_manual']
   prepared.append((pid,qty,round(qty*p['preco_venda'],2),round(qty*cost,2)))
  time=stamp()
  for pid,qty,total,cost in prepared:
   c.execute('INSERT INTO vendas(produto_id,quantidade,data,valor_total,custo_total) VALUES(?,?,?,?,?)',(pid,qty,time,total,cost))
   c.execute('INSERT INTO movimentos_produto(produto_id,quantidade,data,motivo) VALUES(?,?,?,?)',(pid,-qty,time,'Venda'))
 elif route=='noop':pass
 else:raise ValueError('Operação desconhecida.')

class Handler(BaseHTTPRequestHandler):
 def send(self,code,obj):
  data=json.dumps(obj,ensure_ascii=False).encode('utf-8');self.send_response(code);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
 def do_GET(self):
  if urlparse(self.path).path!='/api/state':return self.send(404,{'error':'Não encontrado'})
  try:
   with db() as c:self.send(200,state(c))
  except Exception as e:self.send(500,{'error':str(e)})
 def write(self,delete=False):
  route=urlparse(self.path).path.removeprefix('/api/')
  if route not in {'products','ingredients','product-stock','ingredient-stock','recipe','expenses','sales'}:return self.send(404,{'error':'Rota inexistente'})
  try:
   length=int(self.headers.get('Content-Length','0'))
   if length<=0 or length>100000:raise ValueError('Tamanho inválido.')
   data=json.loads(self.rfile.read(length))
   if not isinstance(data,dict):raise ValueError('Objeto JSON esperado.')
   with db() as c:
    c.execute('BEGIN IMMEDIATE');mutate(c,route,data,delete)
   self.send(200,{'ok':True})
  except (ValueError,KeyError,TypeError,sqlite3.IntegrityError) as e:self.send(400,{'error':str(e)})
  except Exception as e:self.send(500,{'error':str(e)})
 def do_POST(self):self.write()
 def do_DELETE(self):self.write(True)
 def log_message(self,*args):pass
if __name__=='__main__':
 init();print('Bem Salgado API em http://127.0.0.1:8765',flush=True);ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
