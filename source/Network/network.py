import socket
import sys

pico_led = None
STOP = False
def init(SIM=False):
    global pico_led
    if SIM:
        import Robot.simulated as pico_led
    else:
        from picozero import pico_led

def open_socket(ip):
    # Open a socket
    address = ("0.0.0.0", 80)
    connection = socket.socket()
    connection.bind(address)
    connection.listen(1)
    return connection


def webpage():
    fd =  open("Webpage/index.html")
    html = fd.read()
    # html = html.replace('{state}', state)
    # html = html.replace('{temperature}', str(temperature))
    return html


def serve(connection):
    #Start a web server
    pico_led.off()
    while True:
        print("Waiting for Client...")
        client = connection.accept()[0]
        request = client.recv(1024)
        print("Got Request:")
        request = str(request)
        dec = None
        try:
            request = request.split()[1]
            print("split:")
            print(request)
        except IndexError:
            pass
        if request.startswith('/action_page.php?'):
            dec = url_decode(request)
            print(dec)
        elif request == '/stop?':
            global STOP
            STOP = True
            print("STOP pressed")
        elif request == '/close?':
            sys.exit()
        html = webpage()
        client.send(html)
        client.close()
        if dec is not None:
            return dec


CODES = {
    "%2C": ",",
    "%3F": "?",
    "%21": "!",
    "%27": "'",
    "%22": '"',
    "%26": "&",
    "%3D": "=",
    "%2F": "/",
    "%3A": ":",
    "%3B": ";",
    "%28": "(",
    "%29": ")",
    "%0D": "",       
    "%0A": " ",      
    "%25": "%",      
}


def url_decode(url):
    # Decode "/action_page.php?prompt=move+tube"
    params = {}
    if '?' in url:
        query_string = url.split('?', 1)[1]
        for pair in query_string.split('&'):
            if '=' not in pair:
                continue                          
            key, value = pair.split('=', 1)
            value = value.replace('+', ' ')       
            for code in CODES:
                value = value.replace(code, CODES[code])
            params[key] = value.strip()
    return params["prompt"]                                          