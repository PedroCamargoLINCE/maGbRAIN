import importlib.util, json, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COLETA = ROOT / 'projects/REP-0026-monitor-precos/coleta'
if not (COLETA / 'componentes.py').exists():  # caderno novo (scripts/new_group.py) não traz os projetos
    raise unittest.SkipTest('só no caderno com o projeto REP-0026')
sys.path.insert(0, str(COLETA))
spec = importlib.util.spec_from_file_location('componentes', COLETA / 'componentes.py')
comp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comp)


def item(ident, titulo, pix, marketplace=False, disponivel=True):
    return {'id': ident, 'attributes': {'title': titulo, 'price': pix * 1.1, 'price_with_discount': pix, 'offer': None,
            'is_marketplace': marketplace, 'available': disponivel, 'product_link': 'x', 'manufacturer': {'name': 'X'}}}


class Classificar(unittest.TestCase):
    def test_placa_de_video(self):
        g = comp.classificar_gpu
        self.assertEqual(g('Placa de Vídeo Zotac Gaming RTX 5060 Twin Edge OC NVIDIA GeForce, 8GB GDDR7, 128-bits'),
                         {'grupo': 'RTX 5060', 'marca': 'NVIDIA', 'vram': 8})
        self.assertEqual(g('Placa de Vídeo MSI RTX 5060 Ti 8G VENTUS 2X OC PLUS NVIDIA GeForce, 8GB GDDR7')['grupo'], 'RTX 5060 Ti')
        self.assertEqual(g('Placa De Vídeo MSI Geforce Rtx5060 8gb Gdrr7 Ventus Oc Edition')['grupo'], 'RTX 5060')
        self.assertEqual(g('Placa de Vídeo ASRock RX 9060 XT CL 16GO AMD Radeon, 16GB, GDDR6')['grupo'], 'RX 9060 XT')
        self.assertEqual(g('Placa de Vídeo Sapphire RX 7900 XTX Nitro+, 24GB')['grupo'], 'RX 7900 XTX')
        self.assertEqual(g('Placa De Vídeo Husky Alpha RX 580, AMD, 8GB, GDDR5, 256-Bit')['grupo'], 'RX 580')
        self.assertEqual(g('Placa de Vídeo ASUS RTX 4070 SUPER Dual OC 12GB')['grupo'], 'RTX 4070 Super')
        self.assertEqual(g('Placa de Vídeo Intel Arc B580 Limited Edition 12GB')['grupo'], 'Arc B580')
        self.assertEqual(g('placa de video gigabyte rtx 4060 ti eagle 8gb')['grupo'], 'RTX 4060 Ti')
        self.assertIsNone(g('PC Gamer Ryzen 5 5600, RTX 4060, 16GB'))
        self.assertIsNone(g('Placa de Vídeo PNY NVIDIA RTX A2000 12GB'))
        self.assertIsNone(g('Placa de Vídeo Gigabyte GT 1030 2GB'))

    def test_processador(self):
        c = comp.classificar_cpu
        self.assertEqual(c('Processador AMD Ryzen 7 5800X3D, 3.4GHz (4.5GHz Max Turbo), Cache 100MB, AM4'),
                         {'grupo': 'Ryzen 7 5800X3D', 'marca': 'AMD'})
        self.assertEqual(c('Processador AMD Ryzen 5 5500, 3.6GHz, Com Cooler Wraith Stealth')['grupo'], 'Ryzen 5 5500')
        self.assertEqual(c('Processador Intel Core i5-14600KF, 3.5GHz (5.3 GHz Max Turbo), LGA 1700')['grupo'], 'Core i5-14600KF')
        self.assertEqual(c('Processador Intel Core Ultra 5 225F, 3.3GHz (4.9GHz Turbo)')['grupo'], 'Core Ultra 5 225F')
        self.assertEqual(c('processador intel core i3 12100f lga1700')['grupo'], 'Core i3-12100F')
        self.assertIsNone(c('Kit Upgrade Placa Mãe B550 + Processador AMD Ryzen 5 5600'))
        self.assertIsNone(c('Water Cooler para processador Intel Core i9'))
        self.assertIsNone(c('Processador Intel Pentium Gold G7400'))
        self.assertEqual(c('Processador Intel Ultra 5 245k Arrow Lake 4.2ghz LGA 1851')['grupo'], 'Core Ultra 5 245K')
        self.assertEqual(c('Processador Amd Am4 Ryzen 5 R5 9600 3,8ghz 38mb Box')['grupo'], 'Ryzen 5 9600')
        self.assertEqual(c('Processador Intel 1700p Core i5 G12 12400f 2,5ghz - Oem')['grupo'], 'Core i5-12400F')
        self.assertEqual(c('Processador i3-10105f 3.7ghz 6mb LGA 1200')['grupo'], 'Core i3-10105F')
        self.assertIsNone(c('Processador Intel Xeon E5-2650 V4'))

    def test_ssd(self):
        s = comp.classificar_ssd
        self.assertEqual(s('SSD Kingston NV3, 1TB, M.2 2280, PCIe 4.0 x4, NVMe, Leitura: 6000 MB/s'),
                         {'grupo': 'NVMe 1 TB', 'tipo': 'NVMe', 'gb': 1000})
        self.assertEqual(s('SSD Rise Mode Gamer Line, 240GB, 2.5", SATA III, Leitura: 530 MB/s')['grupo'], 'SATA 240-256 GB')
        self.assertEqual(s('SSD Kingston Nv3 500 Gb Nvme M.2 2280')['grupo'], 'NVMe 480-512 GB')
        self.assertEqual(s('ssd kingston nv3 2tb m 2 2280 pcie 4 0 x4 nvme')['grupo'], 'NVMe 2 TB')
        self.assertIsNone(s('SSD Externo Samsung T7, 1TB, USB 3.2'))
        self.assertIsNone(s('HD WD Red Plus, 8TB, 3.5", SATA'))
        self.assertEqual(s('Hd SSD 480GB 2.5" Msi Spatium')['grupo'], 'SATA 480-512 GB')
        self.assertIsNone(s('Dissipador De Calor SSD M.2 Nvme 2280 10GB'))
        self.assertIsNone(s('SSD 1TB'))  # sem dizer se é NVMe ou SATA


class Indice(unittest.TestCase):
    def test_placa_mae(self):
        c = comp.classificar_placa_mae
        a = c('Placa-Mãe ASRock B650M-H/M.2+, Ryzen AM5 B650, Micro ATX, DDR5 - 90-MXBMS0')
        self.assertEqual((a['grupo'], a['soquete'], a['ddr'], a['forma']), ('B650 (AM5)', 'AM5', 'DDR5', 'Micro-ATX'))
        self.assertEqual(c('Placa Mãe ASUS TUF GAMING B860M-PLUS, Intel LGA 1851, mATX, DDR5')['grupo'], 'B860 (LGA1851)')

    def test_fonte(self):
        c = comp.classificar_fonte
        self.assertEqual(c('Fonte MSI MAG A650BN, 650W, 80 Plus Bronze, PFC Ativo, Com Cabo, Preto')['grupo'], '650 W Bronze')
        self.assertEqual(c('Fonte Gamer Rise Mode Zeus, 500W, PFC Ativo, Preto')['grupo'], '500 W sem selo')
        self.assertIsNone(c('Cabo para Fonte Modular 650W'))

    def test_gabinete_cooler_monitor_hd(self):
        self.assertEqual(comp.classificar_gabinete('Gabinete Gamer Husky Dome 30, Micro-ATX, Lateral em Vidro, Sem Fans, Preto')['forma'], 'Micro-ATX')
        ar = comp.classificar_cooler('Air Cooler Gamer Husky Alisius 200, ARGB, AMD/ INTEL, 120mm, 220W - HAC200PT')
        self.assertEqual((ar['grupo'], ar['tdp']), ('Air cooler', 220))
        self.assertEqual(comp.classificar_cooler('Water Cooler MACH1 Logic, RGB, 360mm, AMD e Intel, Preto')['mm'], 360)
        self.assertEqual(comp.classificar_monitor('Monitor Gamer Curvo Rise Mode Prime 27", QHD, 180Hz, 1ms, VA')['grupo'], '27" 1440p')
        self.assertEqual(comp.classificar_hd("HD Surveillance Seagate Skyhawk, 2TB, Cache 256MB, 3.5', SATA")['gb'], 2000)

    def test_ssd_tem_grupo_por_tipo_e_preco_por_tb(self):
        itens = [{'grupo': 'NVMe 1 TB', 'tipo': 'NVMe', 'gb': 1000, 'preco': 400},
                 {'grupo': 'NVMe 1 TB', 'tipo': 'NVMe', 'gb': 1000, 'preco': 500},
                 {'grupo': 'NVMe 2 TB', 'tipo': 'NVMe', 'gb': 2000, 'preco': 900}]
        linhas = {l['grupo']: l for l in comp.indice('ssd', itens, '2026-12-10', 'coletor')}
        self.assertEqual(linhas['NVMe 1 TB']['mediana'], 450)
        self.assertEqual(linhas['NVMe']['n'], 3)
        self.assertEqual(linhas['NVMe']['mediana_por_tb'], 450)

    def test_salvar_dia_ignora_marketplace_e_sem_estoque(self):
        with tempfile.TemporaryDirectory() as d:
            antes, comp.PASTA = comp.PASTA, Path(d)
            try:
                produtos = [comp.ler_produto('gpu', item(1, 'Placa de Vídeo RTX 5060 8GB', 2000)),
                            comp.ler_produto('gpu', item(2, 'Placa de Vídeo RTX 5060 8GB', 2200)),
                            comp.ler_produto('gpu', item(3, 'Placa de Vídeo RTX 5060 8GB', 1000, marketplace=True)),
                            comp.ler_produto('gpu', item(4, 'Placa de Vídeo RTX 5060 8GB', 900, disponivel=False))]
                comp.salvar_dia('gpu', produtos, '2026-12-10')
                comp.salvar_dia('gpu', produtos, '2026-12-11')
                idx = (Path(d) / 'gpu' / 'indice.csv').read_text().splitlines()
                self.assertEqual(idx[1].split(',')[:4], ['2026-12-10', 'RTX 5060', '2', '2100.0'])
                self.assertEqual(len(idx), 3)
                precos = (Path(d) / 'gpu' / 'precos.csv').read_text().splitlines()
                self.assertEqual(len(precos), 5)  # preço igual no segundo dia não gera linha nova
                cat = json.loads((Path(d) / 'gpu' / 'produtos.json').read_text())
                self.assertEqual(cat['1']['grupo'], 'RTX 5060')
                self.assertEqual(cat['1']['visto_ultimo'], '2026-12-11')
            finally:
                comp.PASTA = antes

    def test_indice_mensal_usa_ultima_leitura_e_exige_tres(self):
        def l(data, url, preco, disp='1'):
            return {'data': data, 'loja': 'KaBuM', 'url': url, 'titulo': '', 'grupo': 'Ryzen 5 5600', 'tipo': '', 'gb': '',
                    'preco': str(preco), 'disponivel': disp, 'metodo': 'schema.org', 'copia': ''}
        linhas = [l('2025-03-02', 'https://www.kabum.com.br/produto/1/a', 900), l('2025-03-20', 'https://www.kabum.com.br/produto/1/a', 800),
                  l('2025-03-05', 'https://www.kabum.com.br/produto/2/b', 850), l('2025-03-06', 'https://www.kabum.com.br/produto/3/c', 870),
                  l('2025-03-07', 'https://www.kabum.com.br/produto/4/d', 100, disp='0'),
                  l('2025-04-07', 'https://www.kabum.com.br/produto/4/d', 700)]
        idx = comp.indice_mensal('cpu', linhas)
        self.assertEqual(len(idx), 1)
        self.assertEqual((idx[0]['data'], idx[0]['n'], idx[0]['mediana']), ('2025-03-15', 3, 850))


if __name__ == '__main__':
    unittest.main()


class CommonCrawl(unittest.TestCase):
    def test_blocos_do_indice(self):
        import io, commoncrawl as cc
        idx = ('au,com,x)/ 1\tcdx-00000.gz\t0\t10\t1\n'
               'br,com,kabum)/home 1\tcdx-00001.gz\t20\t10\t3\n'
               'br,com,kabum)/produto/5 1\tcdx-00001.gz\t30\t10\t4\n'
               'br,com,lojas)/ 1\tcdx-00001.gz\t50\t10\t6\n'
               'br,com,zz)/ 1\tcdx-00001.gz\t70\t10\t8\n'
               'com,x)/ 1\tcdx-00002.gz\t0\t10\t9\n')

        class Resposta(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                pass
        antes = cc.urllib.request.urlopen
        cc.urllib.request.urlopen = lambda *a, **k: Resposta(idx.encode())
        try:
            blocos = cc._blocos('CC-MAIN-2026-47', ['br,com,kabum)/produto/', 'br,com,pichau)/'])
        finally:
            cc.urllib.request.urlopen = antes
        self.assertEqual(sorted(b[1] for b in blocos), [20, 30, 50])

    def test_reconhecer_produto_pelo_endereco(self):
        import historico_cc as h
        self.assertEqual(h.reconhecer('memoria ddr5 kingston fury beast 16gb 5600mhz')[0], 'ram')
        self.assertEqual(h.reconhecer('placa de video msi rtx 3050 lp 6gb')[1]['grupo'], 'RTX 3050')
        self.assertEqual(h.reconhecer('processador amd ryzen 5 7600x 6 core')[1]['grupo'], 'Ryzen 5 7600X')
        self.assertEqual(h.reconhecer('ssd kingston nv3 2tb m2 2280 pcie nvme')[1]['grupo'], 'NVMe 2 TB')
        self.assertIsNone(h.reconhecer('cadeira gamer'))
