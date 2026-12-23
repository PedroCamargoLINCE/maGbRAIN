"""Guia do primeiro PC, glossário e monitor no orçamento (REP-0026). O glossário roda no Node."""
import csv, json, re, shutil, subprocess, unittest
from pathlib import Path

from tests.test_monitor_meupc import APP, NAVEGADOR


class Guia(unittest.TestCase):
    def test_paginas_levam_ao_guia(self):
        guia = (APP / 'guia.html').read_text(encoding='utf-8')
        self.assertIn("href: 'guia.html'", (APP / 'painel.js').read_text(encoding='utf-8'))
        for pagina in ['index.html', 'montar.html', 'meu-pc.html']:
            for trecho in re.findall(r'guia\.html(?:#([\w-]+))?', (APP / pagina).read_text(encoding='utf-8')):
                if trecho:
                    self.assertIn(f'id="{trecho}"', guia, pagina)
        marcas = re.findall(r'type="checkbox" value="(\w+)"', guia)
        self.assertEqual(len(marcas), len(set(marcas)))

    def test_ha_monitor_para_cada_uso(self):
        """As mesmas condições de TELA em montar.html, na última leitura da KaBuM."""
        pasta = APP / 'dados/componentes/monitor'
        prod = json.loads((pasta / 'produtos.json').read_text(encoding='utf-8'))
        with open(pasta / 'precos.csv', encoding='utf-8') as f:
            ultimo = {l['id']: l for l in csv.DictReader(f)}
        venda = [p for i, p in prod.items() if not p.get('marketplace') and ultimo.get(i, {}).get('disponivel') == '1']
        for res, hz in [(['1080p'], 0), (['1080p'], 100), (['1440p'], 120), (['1440p', '4K'], 0)]:
            self.assertTrue([p for p in venda if p['res'] in res and (p.get('hz') or 0) >= hz], (res, hz))

    @unittest.skipUnless(shutil.which('node'), 'sem Node')
    def test_glossario(self):
        codigo = NAVEGADOR + (APP / 'painel.js').read_text(encoding='utf-8') + """
            console.log(JSON.stringify([GLOSSARIO.map(g => g.id), GLOSSARIO.every(g => g.diz && g.mais),
              comTermos('Fonte de 550 W dá conta: o PC chega a ~347 W.'), comTermos('Nada técnico aqui.')]))"""
        r = subprocess.run(['node', '-'], input=codigo, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        ids, completo, texto, igual = json.loads(r.stdout)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(completo)
        self.assertEqual(texto, 'Fonte de <button type="button" class="termo" data-termo="watts">550 W</button> dá conta: o PC chega a ~347 W.')
        self.assertEqual(igual, 'Nada técnico aqui.')


if __name__ == '__main__':
    unittest.main()
