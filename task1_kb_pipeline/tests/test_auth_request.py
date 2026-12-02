import urllib.request
import urllib.error

url = "http://127.0.0.1:8000/documents/upload"
request = urllib.request.Request(url, method="POST")

try:
    urllib.request.urlopen(request)
except urllib.error.HTTPError as error:
    print("HTTP status:", error.code)
    print(error.read().decode())
except Exception as error:
    print(type(error).__name__, error)
