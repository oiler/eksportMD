import pytest
from pathlib import Path


SAMPLE_ENEX = """\
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE en-export SYSTEM "http://xml.evernote.com/pub/evernote-export4.dtd">
<en-export export-date="20240101T000000Z" application="Evernote" version="10.0">
  <note>
    <title>Test Note</title>
    <created>20230412T091500Z</created>
    <updated>20240103T142200Z</updated>
    <tag>project</tag>
    <tag>ideas</tag>
    <content><![CDATA[<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd">
<en-note><div><b>Hello</b> world</div></en-note>]]></content>
  </note>
</en-export>
"""

ENEX_WITH_CODE = """\
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE en-export SYSTEM "http://xml.evernote.com/pub/evernote-export4.dtd">
<en-export>
  <note>
    <title>Code Note</title>
    <created>20230412T091500Z</created>
    <updated>20230412T091500Z</updated>
    <content><![CDATA[<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd">
<en-note>
  <div style="font-family: monospace;">print("hello")</div>
  <div>Normal text</div>
</en-note>]]></content>
  </note>
</en-export>
"""


@pytest.fixture
def sample_enex(tmp_path):
    f = tmp_path / "test-notebook.enex"
    f.write_text(SAMPLE_ENEX)
    return f


@pytest.fixture
def output_dir(tmp_path):
    d = tmp_path / "vault"
    d.mkdir()
    return d
