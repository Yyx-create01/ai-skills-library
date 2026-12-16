"""Embed report images and link displayed ASINs. No network access or dependencies."""
import argparse
import base64
import binascii
import html
from html.parser import HTMLParser
import json
import mimetypes
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import unquote, urlsplit

ASIN = re.compile(r'(?<![A-Za-z0-9])B[A-Z0-9]{9}(?![A-Za-z0-9])')
CSS_URL = re.compile(r'url\(\s*([\x22\x27]?)(.*?)\1\s*\)', re.I | re.S)
SKIP_TEXT = {'script', 'style', 'title', 'textarea', 'code', 'pre'}


def set_attribute(tag, name, value):
    pattern = re.compile(r'(?<![\w:-])' + re.escape(name) +
                         r'\s*=\s*(?:"[^"]*"|\x27[^\x27]*\x27|[^\s>]+)', re.I)
    attribute = name + '="' + html.escape(value, quote=True) + '"'
    if pattern.search(tag):
        return pattern.sub(lambda _: attribute, tag, count=1)
    return re.sub(r'\s*/?>$', lambda m: ' ' + attribute + m.group(), tag, count=1)


def srcset_items(value):
    # URLs may contain commas (notably data URIs); descriptors separate candidates.
    value = value.lstrip(' ,\t\r\n')
    while value:
        match = re.match(r'\S+', value)
        url = match.group()
        value = value[match.end():]
        if url.endswith(','):
            yield url.rstrip(','), ''
        else:
            descriptor, separator, value = value.partition(',')
            descriptor = descriptor.strip()
            if descriptor and not re.fullmatch(r'\d+(?:\.\d+)?[wx]', descriptor):
                raise ValueError('Unsupported srcset descriptor: ' + descriptor)
            yield url, descriptor
        value = value.lstrip(' ,\t\r\n')


class Report(HTMLParser):
    def __init__(self, source, domain, check_only=False):
        super().__init__(convert_charrefs=False)
        self.source, self.domain, self.check_only = source, domain, check_only
        self.parts, self.stack, self.anchor = [], [], None
        self.images, self.embedded, self.linked, self.asin_links = 0, 0, 0, 0

    def image(self, value):
        self.images += 1
        if value.startswith('data:'):
            header, separator, payload = value.partition(',')
            payload = payload.split('#', 1)[0]
            if not separator or not header.lower().startswith('data:image/') or not payload:
                raise ValueError('Invalid image data URI')
            try:
                data = base64.b64decode(payload, validate=True) if ';base64' in header.lower() else unquote(payload).encode()
            except (ValueError, binascii.Error):
                raise ValueError('Invalid image payload') from None
            if not data:
                raise ValueError('Empty image payload')
            if header.lower().startswith('data:image/svg+xml'):
                self.check_svg(data)
            return value
        if self.check_only:
            raise ValueError('Image is not embedded: ' + value[:180])
        url = urlsplit(value)
        if url.scheme or url.netloc:
            raise ValueError('Acquire image locally before packaging: ' + value[:180])
        path = (self.source.parent / unquote(url.path)).resolve()
        if not path.is_relative_to(self.source.parent.resolve()):
            raise ValueError('Image must be inside the report folder: ' + value)
        mime = mimetypes.guess_type(path.name)[0]
        if not mime or not mime.startswith('image/'):
            raise ValueError('Unsupported image type: ' + value)
        data = path.read_bytes()
        if not data:
            raise ValueError('Empty image file: ' + value)
        if mime == 'image/svg+xml':
            self.check_svg(data)
        self.embedded += 1
        return 'data:' + mime + ';base64,' + base64.b64encode(data).decode() + (('#' + url.fragment) if url.fragment else '')

    @staticmethod
    def check_svg(data):
        text = data.decode('utf-8-sig')
        refs = re.findall(r'(?:href|xlink:href)\s*=\s*[\x22\x27]([^\x22\x27]+)', text, re.I)
        refs += [m.group(2) for m in CSS_URL.finditer(text)]
        if re.search(r'<script\b|@import\b|<!ENTITY\b|<!DOCTYPE\b', text, re.I) or any(not ref.startswith(('#', 'data:')) for ref in refs):
            raise ValueError('SVG depends on external resources; use a self-contained SVG or PNG')

    def css(self, value):
        if re.search(r'@import\b', value, re.I):
            raise ValueError('Inline CSS imports are not portable')
        return CSS_URL.sub(lambda m: m.group() if m.group(2).startswith('#') else 'url("' + self.image(m.group(2)) + '")', value)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        raw = self.get_starttag_text()
        if tag == 'base' or (tag == 'script' and attributes.get('src')) or (tag == 'link' and attributes.get('rel', '').lower() == 'stylesheet'):
            raise ValueError('Inline layout/scripts and remove base/stylesheet dependencies before packaging')
        for name in ('style',):
            if name in attributes:
                raw = set_attribute(raw, name, self.css(attributes[name]))
        image_attrs = ('src',) if tag == 'img' or (tag == 'input' and attributes.get('type') == 'image') else ()
        if tag == 'image':
            image_attrs = ('href', 'xlink:href')
        if tag == 'video':
            image_attrs = ('poster',)
        for name in image_attrs:
            if name in attributes:
                raw = set_attribute(raw, name, self.image(attributes[name]))
        if tag == 'img' and not attributes.get('src') and not attributes.get('srcset'):
            raise ValueError('Image has no source; resolve lazy-loaded images before packaging')
        if tag in ('img', 'source') and attributes.get('srcset'):
            values = [self.image(url) + ((' ' + descriptor) if descriptor else '') for url, descriptor in srcset_items(attributes['srcset'])]
            raw = set_attribute(raw, 'srcset', ', '.join(values))
        if tag == 'a':
            if self.anchor is not None:
                raise ValueError('Nested report links')
            self.anchor = {'href': attributes.get('href', ''), 'asins': set()}
        self.parts.append(raw)
        if tag not in {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        if tag == 'a' and self.anchor is not None:
            for asin in self.anchor['asins']:
                link = urlsplit(self.anchor['href'])
                if link.scheme != 'https' or link.netloc.lower() not in (self.domain, 'www.' + self.domain) or not re.match(r'^/(?:dp|gp/product)/' + asin + r'(?:[/?]|$)', link.path):
                    raise ValueError('Displayed ASIN must link to its marketplace product page: ' + asin + ' -> ' + self.anchor['href'])
                self.asin_links += 1
            self.anchor = None
        if tag in self.stack:
            self.stack = self.stack[:len(self.stack) - 1 - self.stack[::-1].index(tag)]
        self.parts.append('</' + tag + '>')

    def handle_data(self, data):
        if self.stack and self.stack[-1] == 'style':
            data = self.css(data)
        elif not any(tag in SKIP_TEXT for tag in self.stack):
            found = ASIN.findall(data)
            if self.anchor is not None:
                self.anchor['asins'].update(found)
            elif found:
                if self.check_only:
                    raise ValueError('Displayed ASIN is not clickable: ' + found[0])
                def link(match):
                    self.linked += 1
                    asin = match.group()
                    return '<a href="https://www.' + self.domain + '/dp/' + asin + '" target="_blank" rel="noopener noreferrer">' + asin + '</a>'
                data = ASIN.sub(link, data)
        self.parts.append(data)

    def handle_entityref(self, name):
        self.parts.append('&' + name + ';')

    def handle_charref(self, name):
        self.parts.append('&#' + name + ';')

    def handle_comment(self, data):
        self.parts.append('<!--' + data + '-->')

    def handle_decl(self, data):
        self.parts.append('<!' + data + '>')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--amazon-domain', required=True, help='Report marketplace, e.g. amazon.com or amazon.co.jp')
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    domain = args.amazon_domain.lower().removeprefix('www.')
    if not re.fullmatch(r'amazon\.[a-z]{2,3}(?:\.[a-z]{2,3})?', domain):
        parser.error('Use the Amazon domain for the report marketplace, without a URL path')
    if args.check_only and args.output:
        parser.error('--check-only does not write an output')
    source = args.input.resolve()
    target = (args.output or source.with_name(source.stem + '-便携版.html')).resolve()
    if not args.check_only and source == target:
        parser.error('Write a new file; preserve the original report')
    try:
        original = source.read_bytes()
        report = Report(source, domain, args.check_only)
        report.feed(original.decode('utf-8-sig'))
        report.close()
        if report.anchor is not None:
            raise ValueError('Unclosed report link')
        if not args.check_only:
            document = ''.join(report.parts)
            verified = Report(source, domain, True)
            verified.feed(document)
            verified.close()
            target.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temp:
                temporary = Path(temp.name)
                temp.write(document.encode('utf-8'))
            try:
                os.replace(temporary, target)
            finally:
                temporary.unlink(missing_ok=True)
            if source.read_bytes() != original:
                raise ValueError('Original report changed during packaging')
        print(json.dumps({'status': 'passed', 'output': None if args.check_only else str(target),
                          'image_references': report.images, 'newly_embedded': report.embedded,
                          'new_asin_links': report.linked, 'existing_asin_links': report.asin_links}, ensure_ascii=False))
    except (ValueError, OSError) as error:
        parser.exit(1, 'Report check failed: ' + str(error) + '\n')


if __name__ == '__main__':
    main()
