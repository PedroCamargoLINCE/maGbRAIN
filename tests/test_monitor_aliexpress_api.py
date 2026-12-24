"""API oficial do AliExpress (REP-0026): assinatura, leitura da resposta e escolha dos anúncios. Sem rede e sem chave."""
import contextlib, hashlib, hmac, io, json, sys, unittest, urllib.parse
from pathlib import Path
from unittest import mock

COLETA = Path(__file__).resolve().parents[1] / 'projects/REP-0026-monitor-precos/coleta'
if not COLETA.exists():  # caderno novo (scripts/new_group.py) não traz os projetos
    raise unittest.SkipTest('só no caderno com o projeto REP-0026')
sys.path.insert(0, str(COLETA))
import aliexpress_api as api  # noqa: E402


def resposta(corpo, pedidos=None):
    def abrir(req, timeout=0):
        if pedidos is not None:
            pedidos.append(dict(urllib.parse.parse_qsl(req.data.decode())))
        return contextlib.closing(io.BytesIO(json.dumps(corpo).encode()))
    return abrir


def produtos(*itens):
    return {'aliexpress_affiliate_product_query_response': {'resp_result': {'resp_code': 200, 'result': {'products': {'product': [
        {'product_id': i, 'product_title': t, 'target_sale_price': p, 'target_sale_price_currency': m, 'product_detail_url': 'https://x'} for i, t, p, m in itens]}}}}}


class API(unittest.TestCase):
    def test_assinatura(self):
        esperado = hmac.new(b's', b'a1b2', hashlib.sha256).hexdigest().upper()
        self.assertEqual(api.assinar({'b': 2, 'a': 1, 'vazio': '', 'sign': 'x'}, 's'), esperado)

    def test_buscar(self):
        pedidos = []
        r = api.buscar('RX 580', 'chave', 'segredo', resposta(produtos((1, 'RX 580 8GB', '80.5', 'USD'), (2, 'em real', '9', 'BRL'), (3, 'sem preço', '', 'USD')), pedidos))
        self.assertEqual([(a['id'], a['usd']) for a in r], [('1', 80.5)])
        p = pedidos[0]
        self.assertEqual((p['ship_to_country'], p['target_currency'], p['method']), ('BR', 'USD', 'aliexpress.affiliate.product.query'))
        self.assertEqual(p['sign'], api.assinar(p, 'segredo'))
        self.assertNotIn('segredo', json.dumps(p))

    def test_erro_da_api(self):
        with self.assertRaisesRegex(api.ErroDaAPI, 'IncompleteSignature'):
            api.buscar('x', 'c', 's', resposta({'error_response': {'code': 'IncompleteSignature', 'msg': 'inválida'}}))

    def test_sem_chave_nao_faz_nada(self):
        with mock.patch.dict('os.environ', {'ALIEXPRESS_APP_KEY': '', 'ALIEXPRESS_APP_SECRET': ''}), mock.patch.object(api, 'buscar') as b, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(api.main(['conferir', 'pecas']), 0)
        b.assert_not_called()

    def test_titulos(self):
        def grupo(peca, t):
            a = api.ler_anuncio(peca, {'titulo': t})
            return a and a['grupo']
        for peca, t, g in [('gpu', 'SOYO AMD Radeon RX 580 8GB GDDR5 256Bit Gaming Graphics Card', 'RX 580'),
                           ('gpu', 'MLLSE RTX 3060 12GB / RTX 3050 8GB Graphics Card', None),
                           ('cpu', 'AMD Ryzen 5 5500 R5 5500 3.6 GHz 6-Core CPU Processor AM4', 'Ryzen 5 5500'),
                           ('cpu', 'AMD Ryzen 5 5600 R5 5600X R7 5700X CPU', None),
                           ('cpu', 'Machinist B450 motherboard kit Ryzen 5 5500', None),
                           ('ssd', 'Fanxiang S500 Pro SSD 1TB NVMe M.2 PCIe 3.0 3500MB/s', 'NVMe 1 TB'),
                           ('ssd', 'KingSpec M2 SSD NVMe 512GB 1TB 2TB', None),
                           ('ram', 'Kingbank DDR4 16GB 3200MHz Desktop Memory', 'DDR4 16 GB'),
                           ('ram', 'CUSU DDR5 5600MHz 16gb 32gb 64gb Memory Ram', None)]:
            self.assertEqual(grupo(peca, t), g, t)

    def test_isca(self):
        a = [{'peca': 'gpu', 'grupo': 'RX 580', 'vram': 8, 'usd': u} for u in (80, 85, 90, 12)]
        self.assertEqual([x['usd'] for x in api.sem_isca(a)], [80, 85, 90])

    def test_buscas_vem_da_loja_brasileira(self):
        for peca in api.PECAS:
            self.assertTrue(api.buscas(peca), peca)


if __name__ == '__main__':
    unittest.main()
