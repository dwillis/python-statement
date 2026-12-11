#!/usr/bin/env python3
"""Offline tests for the 20 member scrapers repaired after the 2026-12-03 health check.

Each fixture in tests/fixtures/member_scrapers/ holds the first two release entries of the member's live listing page
(captured 2026-12-11, scripts/styles/images stripped, long text shortened). expected.json holds the title, date, absolute URL
and the listing URL requested for page 1. No network access.
"""

import json
import os
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from python_statement import Scraper
from python_statement.config import SCRAPER_CONFIG, validate_config

FIXTURES = os.path.join(os.path.dirname(__file__), 'fixtures', 'member_scrapers')
with open(os.path.join(FIXTURES, 'expected.json'), encoding='utf-8') as f:
    EXPECTED = json.load(f)

# Host each scraper must stay on (guards against a config entry pointing at another member's site).
HOSTS = {
    'comer': 'comer.house.gov', 'cornyn': 'cornyn.senate.gov', 'curtis': 'curtis.senate.gov',
    'davidson': 'davidson.house.gov', 'fischbach': 'fischbach.house.gov', 'fischer': 'fischer.senate.gov',
    'gimenez': 'gimenez.house.gov', 'landsman': 'landsman.house.gov', 'luna': 'luna.house.gov',
    'lynch': 'lynch.house.gov', 'mast': 'mast.house.gov', 'mikelee': 'lee.senate.gov',
    'morrison': 'morrison.house.gov', 'norcross': 'norcross.house.gov', 'paul': 'paul.senate.gov',
    'sessions': 'sessions.house.gov', 'stanton': 'stanton.house.gov', 'sullivan': 'sullivan.senate.gov',
    'warren': 'warren.senate.gov', 'yakym': 'yakym.house.gov',
}

# Listing URL requested for page 2. Three pagination styles: WordPress /page/N/, Elementor ?e-page-<id>=N, 0-based ?page=N-1.
PAGE2 = {
    'comer': 'https://comer.house.gov/category/press-releases/page/2/',
    'cornyn': 'https://www.cornyn.senate.gov/news/?jsf=jet-engine:default&pagenum=2',
    'curtis': 'https://www.curtis.senate.gov/newsroom/press-releases/?e-page-1687717=2',
    'davidson': 'https://davidson.house.gov/media/press-releases?page=1',
    'fischbach': 'https://fischbach.house.gov/media/press-releases?page=1',
    'fischer': 'https://www.fischer.senate.gov/newsroom/press-releases/?e-page-1687717=2',
    'gimenez': 'https://gimenez.house.gov/media/press-releases?page=1',
    'landsman': 'https://landsman.house.gov/media/press-releases?page=1',
    'luna': 'https://luna.house.gov/news/documentquery.aspx?Page=2',
    'lynch': 'https://lynch.house.gov/category/press-releases/page/2/',
    'mast': 'https://mast.house.gov/category/press-releases/page/2/',
    'mikelee': 'https://www.lee.senate.gov/news/press-releases/?e-page-1687717=2',
    'morrison': 'https://morrison.house.gov/news?PageNum_rs=2',
    'norcross': 'https://norcross.house.gov/media/press-releases?page=1',
    'paul': 'https://www.paul.senate.gov/news/page/2/',
    'sessions': 'https://sessions.house.gov/press-releases?page=1',
    'stanton': 'https://stanton.house.gov/media/press-releases?page=1',
    'sullivan': 'https://www.sullivan.senate.gov/newsroom/press-releases/?e-page-50b6ca3=2',
    'warren': 'https://www.warren.senate.gov/newsroom/press-releases/?e-page-2ba521a=2',
    'yakym': 'https://yakym.house.gov/media-center/press-releases?page=1',
}


def fixture_soup(name):
    with open(os.path.join(FIXTURES, name + '.html'), encoding='utf-8') as f:
        return BeautifulSoup(f.read(), 'lxml')


def run(name, page, soup):
    """Run one scraper with open_html patched; return (results, listing URLs requested)."""
    requested = []

    def fake_open_html(url):
        requested.append(url)
        return soup

    with patch.object(Scraper, 'open_html', side_effect=fake_open_html):
        return Scraper.run_scraper(name, page), requested


class TestFixedMemberScrapers(unittest.TestCase):

    def test_config_is_valid(self):
        validate_config()

    def test_every_scraper_has_a_fixture_and_a_page2_url(self):
        self.assertEqual(set(EXPECTED), set(HOSTS))
        self.assertEqual(set(PAGE2), set(HOSTS))

    def test_page1_items(self):
        for name, exp in EXPECTED.items():
            with self.subTest(scraper=name):
                results, requested = run(name, 1, fixture_soup(name))
                self.assertEqual(requested, [exp['first_url_requested']])
                self.assertEqual(
                    [{'title': r['title'], 'date': r['date'].isoformat(), 'url': r['url']} for r in results],
                    exp['items'])

    def test_page2_url(self):
        empty = BeautifulSoup('<html></html>', 'lxml')
        for name, url in PAGE2.items():
            with self.subTest(scraper=name):
                results, requested = run(name, 2, empty)
                self.assertEqual(requested, [url])
                self.assertEqual(results, [])

    def test_urls_stay_on_the_members_site(self):
        for name, exp in EXPECTED.items():
            host = HOSTS[name]
            config_host = urlsplit(SCRAPER_CONFIG[name]['url_base']).netloc
            self.assertTrue(config_host.removeprefix('www.') == host, name)
            for item in exp['items']:
                self.assertTrue(urlsplit(item['url']).netloc.removeprefix('www.') == host, (name, item['url']))

    def test_result_shape_matches_other_scrapers(self):
        results, _ = run('comer', 1, fixture_soup('comer'))
        self.assertEqual(sorted(results[0]), ['date', 'domain', 'source', 'title', 'url'])

    def test_direct_cornyn_call_uses_the_config(self):
        # The old hand-written cornyn() was removed; Scraper.cornyn() is now the generated wrapper, same as run_scraper.
        requested = []

        def fake_open_html(url):
            requested.append(url)
            return fixture_soup('cornyn')

        with patch.object(Scraper, 'open_html', side_effect=fake_open_html):
            direct = Scraper.cornyn(page=1)
        self.assertEqual(requested, [EXPECTED['cornyn']['first_url_requested']])
        self.assertEqual([r['url'] for r in direct], [i['url'] for i in EXPECTED['cornyn']['items']])


class TestNewscontentSelector(unittest.TestCase):
    """senate_drupal_newscontent reads '#newscontent h2' (older sites) and '#newscontent h3.title' (morrison)."""

    H2_PAGE = (
        '<div id="newscontent"><div id="press">\n'
        '<span class="date black">12.03.26</span>\n<h2><a href="/media/press-releases/old-style-release">Old style release</a></h2>\n'
        '</div></div>')  # the date is read two siblings before the heading, so the newlines matter

    def test_h2_layout_still_parses(self):
        with patch.dict(SCRAPER_CONFIG, {'h2probe': {'method': 'senate_drupal_newscontent',
                                                      'url_base': 'https://probe.house.gov/media/press-releases'}}):
            results, _ = run('h2probe', 1, BeautifulSoup(self.H2_PAGE, 'lxml'))
        self.assertEqual([(r['title'], r['date'].isoformat(), r['url']) for r in results],
                         [('Old style release', '2026-12-03',
                           'https://probe.house.gov/media/press-releases/old-style-release')])

    def test_h3_title_layout_parses(self):
        results, _ = run('morrison', 1, fixture_soup('morrison'))
        self.assertEqual(len(results), 2)
        self.assertTrue(all(r['date'] for r in results))


if __name__ == '__main__':
    unittest.main()
