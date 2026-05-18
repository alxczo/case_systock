import pandas as pd
import numpy as np
from sqlalchemy import create_engine, inspect, text

def carregar_e_tratar_dados(caminho_planilha, string_conexao):
    engine = create_engine(string_conexao)
    print("Conexão estabelecida com sucesso!")
    
    inspector = inspect(engine)

    abas = {
        'fornecedor': 'fornecedor',
        'produtos_filial': 'produtos_filial',  
        'venda': 'venda',
        'pedido_compra': 'pedido_compra',
        'entradas_mercadoria': 'entradas_mercadoria'
    }
    
    for aba, tabela in abas.items():
        print(f"\n>>> Processando aba: {aba} -> Tabela: {tabela}")
        
        try:
            df = pd.read_excel(caminho_planilha, sheet_name=aba)
            
            df.columns = [str(col).strip() for col in df.columns]
            
            if tabela == 'fornecedor':
                df.rename(columns={'idfornecedor': 'fornecedor_id', 'idforncedor': 'fornecedor_id'}, inplace=True, errors='ignore')
                df.dropna(subset=['fornecedor_id', 'razao_social'], inplace=True)
                df.drop_duplicates(subset=['fornecedor_id'], inplace=True)
                
            elif tabela == 'produtos_filial':
                df.rename(columns={'idproduto': 'produto_id', 'decricao': 'descricao'}, inplace=True, errors='ignore')
                df['estoque'] = pd.to_numeric(df['estoque'], errors='coerce').fillna(0)
                df.dropna(subset=['filial_id', 'produto_id'], inplace=True)
                df.drop_duplicates(subset=['filial_id', 'produto_id'], inplace=True)
                
            elif tabela == 'venda':
                df['data_emissao'] = pd.to_datetime(df['data_emissao'], errors='coerce')
                df['qtde_vendida'] = pd.to_numeric(df['qtde_vendida'], errors='coerce').fillna(0)
                df['valor_unitario'] = pd.to_numeric(df['valor_unitario'], errors='coerce').fillna(0.0)
                df.dropna(subset=['filial_id', 'venda_id', 'data_emissao', 'produto_id', 'item', 'horariomov'], inplace=True)
                df.drop_duplicates(subset=['filial_id', 'venda_id', 'data_emissao', 'produto_id', 'item', 'horariomov'], inplace=True)
                
            elif tabela == 'pedido_compra':
                df['data_pedido'] = pd.to_datetime(df['data_pedido'], errors='coerce')
                df['data_entrega'] = pd.to_datetime(df['data_entrega'], errors='coerce')
                df['qtde_pedida'] = pd.to_numeric(df['qtde_pedida'], errors='coerce').fillna(0)
                df['qtde_entregue'] = pd.to_numeric(df['qtde_entregue'], errors='coerce').fillna(0)
                df['qtde_pendente'] = df['qtde_pedida'] - df['qtde_entregue']
                df.dropna(subset=['pedido_id', 'item', 'produto_id'], inplace=True)
                df.drop_duplicates(subset=['pedido_id', 'item', 'produto_id'], inplace=True)
                
            elif tabela == 'entradas_mercadoria':
                df['data_entrada'] = pd.to_datetime(df['data_entrada'], errors='coerce')
                df['qtde_recebida'] = pd.to_numeric(df['qtde_recebida'], errors='coerce').fillna(0)
                df['custo_unitario'] = pd.to_numeric(df['custo_unitario'], errors='coerce').fillna(0.0)
                df.dropna(subset=['ordem_compra', 'item', 'produto_id', 'nro_nfe'], inplace=True)
                df.drop_duplicates(subset=['ordem_compra', 'item', 'produto_id', 'nro_nfe'], inplace=True)

            colunas_texto = df.select_dtypes(include=['object', 'string']).columns
            for col in colunas_texto:
                df[col] = df[col].astype(str).str.strip()
                df[col] = df[col].apply(lambda x: str(x).encode('utf-8', errors='replace').decode('utf-8'))

            colunas_reais_banco = [c['name'] for c in inspector.get_columns(tabela, schema='public')]
            colunas_para_inserir = [col for col in df.columns if col in colunas_reais_banco]
            df = df[colunas_para_inserir]

            if not df.empty:
                with engine.begin() as conexao_limpa:
                    conexao_limpa.execute(text(f"TRUNCATE TABLE public.{tabela} CASCADE;"))
                    df.to_sql(tabela, con=conexao_limpa, if_exists='append', index=False, schema='public')
                    print(f"Sucesso: {len(df)} registros inseridos na tabela '{tabela}'.")
            else:
                print(f"Aviso: O DataFrame para '{tabela}' ficou vazio após os filtros.")
                
        except Exception as e:
            print(f"Erro ao processar/inserir a tabela '{tabela}': {e}")
            continue

carregar_e_tratar_dados(
    'base_teste_systock.xlsx', 
    'postgresql+pg8000://postgres:123456@localhost:5432/postgres'
)