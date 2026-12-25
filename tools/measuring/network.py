"""Reading over the network from public archives, which now and then drop a call. One dropped call out of hundreds must not end the work of minutes."""
import http.client
import sys
import time

WAIT = 2.0
# For rasterio.Env. Left alone it waits half a minute before it asks again.
NETWORK = {"GDAL_HTTP_MAX_RETRY": "3", "GDAL_HTTP_RETRY_DELAY": "2", "GDAL_HTTP_TIMEOUT": "60"}


def patiently(read, name, tries=4):
    """What `read()` gives. If `name` lies in the network and reading fails, it is tried again after 2, 4 and 8 seconds, and then the error stands.
    A file on this computer is tried once: waiting does not make it appear."""
    name = str(name)
    if not name.startswith(("http", "/vsicurl", "/vsis3", "/vsigs", "/vsiaz")): return read()
    for nth in range(tries):
        try: return read()
        # rasterio's own errors and those of urllib are of the first kind, an answer that ends too soon is of the second.
        except (OSError, http.client.HTTPException) as error:
            if nth + 1 == tries: raise
            # Not the whole address: a key may stand behind the question mark.
            print(f"{name.split('?')[0].rsplit('/', 1)[-1]}: {type(error).__name__}, once more in {WAIT * 2 ** nth:.0f} s", file=sys.stderr, flush=True)
            time.sleep(WAIT * 2 ** nth)
            if "rasterio" in sys.modules:
                # GDAL keeps what it was sent, an answer that broke off as well, and would read that again.
                from rasterio.cache import invalidate_all
                invalidate_all()
