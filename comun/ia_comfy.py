"""Hablar con ComfyUI: pedir algo y subir una imagen."""
import io, json, urllib.request, uuid
URL = 'http://127.0.0.1:8188'

def pedir(ruta, datos=None, tipo='application/json'):
    r = urllib.request.Request(URL + ruta, data=datos, headers={'Content-Type': tipo} if datos else {}); return urllib.request.urlopen(r, timeout=600).read()

def subir(img, nombre):
    b = io.BytesIO(); img.save(b, 'PNG'); lim = uuid.uuid4().hex
    cuerpo = f'--{lim}\r\nContent-Disposition: form-data; name="image"; filename="{nombre}"\r\nContent-Type: image/png\r\n\r\n'.encode() + b.getvalue() + \
             f'\r\n--{lim}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--{lim}--\r\n'.encode()
    return json.loads(pedir('/upload/image', cuerpo, f'multipart/form-data; boundary={lim}'))['name']
