#!/usr/bin/env python3
"""Offline tests for the five congressional leadership-office scrapers (not members' own sites).

Each fixture in tests/fixtures/leadership_offices/ holds the first two release entries of the office's live listing page
(captured 2026-12-19, scripts/styles/images stripped, long text shortened). No network access.
"""

import os
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from python_statement import Scraper
from python_statement.config import SCRAPER_CONFIG, validate_config

FIXTURES = os.path.join(os.path.dirname(__file__), 'fixtures', 'leadership_offices')

# name -> (host, URL requested for page 1, URL requested for page 2 (None: first page only), expected first two items)
EXPECTED = {
    'senate_democratic_leader': (
        'democrats.senate.gov',
        'https://www.democrats.senate.gov/newsroom/press-releases?pagenum_rs=1',
        'https://www.democrats.senate.gov/newsroom/press-releases?pagenum_rs=2',
        [('2026-12-18', 'ICYMI – WSJ: Schumer Demands StubHub Reverse New Arbitration Rules'),
         ('2026-12-18', 'Leader Schumer Statement Celebrating The Passage Of The Farm Bill')]),
    'senate_republican_leader': (
        'republicanleader.senate.gov',
        'https://www.republicanleader.senate.gov/newsroom/press-releases/?e-page-1687717=1',
        'https://www.republicanleader.senate.gov/newsroom/press-releases/?e-page-1687717=2',
        [('2026-12-18', 'Thune Joins The Hugh Hewitt Show'), ('2026-12-15', None)]),
    'house_democratic_leader': (
        'democraticleader.house.gov',
        'https://democraticleader.house.gov/media/press-releases',
        None,     # ?page=N pages repeat and skip items (tied dates), so only the first page is read
        [('2026-12-19', None), ('2026-12-17', None)]),
    'house_majority_leader': (
        'majorityleader.gov',
        'https://www.majorityleader.gov/news/documentquery.aspx?DocumentTypeID=27&Page=1',
        'https://www.majorityleader.gov/news/documentquery.aspx?DocumentTypeID=27&Page=2',
        [('2026-12-16', 'Scalise Reflects on 12 Years in House Leadership'),
         ('2026-12-15', "The Leader's Floor Lookout: Tuesday, December 15, 2026")]),
    'speaker': (
        'speaker.gov',
        'https://www.speaker.gov/category/press-releases/page/1/',
        'https://www.speaker.gov/category/press-releases/page/2/',
        [('2026-12-16', 'House Passes Legislation to Take Care of America’s Veterans'), ('2026-12-16', 'House Passes ROTOR Act')]),
}


def fixture_soup(name):
    with open(os.path.join(FIXTURES, name + '.html'), encoding='utf-8') as f:
        return BeautifulSoup(f.read(), 'lxml')


def run(name, page, soup):
    requested = []

    def fake_open_html(url):
        requested.append(url)
        return soup

    with patch.object(Scraper, 'open_html', side_effect=fake_open_html):
        return Scraper.run_scraper(name, page), requested


class TestLeadershipOfficeScrapers(unittest.TestCase):

    def test_config_is_valid(self):
        validate_config()

    def test_page1_items(self):
        for name, (host, first, _, items) in EXPECTED.items():
            with self.subTest(scraper=name):
                results, requested = run(name, 1, fixture_soup(name))
                self.assertEqual(requested, [first])
                self.assertEqual(len(results), 2)
                for r, (day, title) in zip(results, items):
                    self.assertEqual(r['date'].isoformat(), day)
                    if title:
                        self.assertEqual(r['title'], title)
                    self.assertTrue(r['title'])
                    self.assertEqual(urlsplit(r['url']).netloc.removeprefix('www.'), host)
                    self.assertTrue(r['url'].startswith('https://'))

    def test_page2_url(self):
        empty = BeautifulSoup('<html></html>', 'lxml')
        for name, (_, _, second, _) in EXPECTED.items():
            if second is None:
                continue
            with self.subTest(scraper=name):
                results, requested = run(name, 2, empty)
                self.assertEqual(requested, [second])
                self.assertEqual(results, [])

    def test_house_democratic_leader_has_no_paging(self):
        # its ?page=N pages overlap and skip items, so every page number requests the first page
        empty = BeautifulSoup('<html></html>', 'lxml')
        _, requested = run('house_democratic_leader', 3, empty)
        self.assertEqual(requested, [EXPECTED['house_democratic_leader'][1]])

    def test_config_host_matches(self):
        for name, (host, *_rest) in EXPECTED.items():
            self.assertEqual(urlsplit(SCRAPER_CONFIG[name]['url_base']).netloc.removeprefix('www.'), host)


if __name__ == '__main__':
    unittest.main()
