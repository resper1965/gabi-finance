-- O Nibo foi descartado (decisão do Ricardo, 01/12/2026). Sai tudo o que existia só por causa dele:
-- as NFS-e importadas (nota_fiscal), o casamento delas com o extrato (recebimento_nota), as colunas de equivalência com o Nibo e o parâmetro do sócio.
-- O "a receber" passa a ser a estimativa do Ricardo (receber_manual), confirmada pelo Open Finance. O instalador faz backup do banco antes de aplicar.
-- recebimento_nota referencia nota_fiscal: cai primeiro.
drop table recebimento_nota;
drop table nota_fiscal;
alter table categoria drop column nibo_category_id;
alter table conta drop column nibo_account_id;
delete from parametro where chave = 'nibo_socio_id';
