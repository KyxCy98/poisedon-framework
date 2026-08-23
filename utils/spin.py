import time
from halo import Halo

def spin(data):
    spinner = Halo(text=f"{data}", spinner='dots')
    spinner.start()
    time.sleep(3)
    spinner.succeed('Done!')
