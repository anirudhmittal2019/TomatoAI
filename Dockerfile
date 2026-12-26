FROM python:3.12-slim
WORKDIR /srv
COPY . .
RUN pip install --no-cache-dir -r requirements.txt && python -c "import urllib.request as u,zipfile,io;zipfile.ZipFile(io.BytesIO(u.urlopen('https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832535136-tomato_ads_v1.zip').read())).extractall('raw')" \
 && python pipeline/build.py $(dirname $(find /srv/raw -name orders.csv)) && python analysis/analyze.py
CMD gunicorn --chdir app -b 0.0.0.0:${PORT:-8000} --timeout 60 server:app
