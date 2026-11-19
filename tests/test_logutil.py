from app.logutil import safe_url, scrub


def test_query_userinfo_and_fragment_are_removed():
    assert safe_url('https://user:pass@example.com:8443/watch/abc?v=1&token=SECRET#t=5') == \
        'https://example.com:8443/watch/abc'
    assert safe_url('https://youtu.be/xyz?si=AAA') == 'https://youtu.be/xyz'
    assert safe_url('not a url?token=1') == 'not a url'
    assert safe_url(None) == ''


def test_scrub_cleans_urls_inside_messages():
    text = 'ERROR: [generic] Unable to download webpage: https://a.example/v?sig=SECRET (caused by x)'
    cleaned = scrub(text)
    assert 'SECRET' not in cleaned
    assert 'https://a.example/v' in cleaned
def test_bad_port():
    assert safe_url('http://host:notaport/p?q=1') == '<unparsable url>'
