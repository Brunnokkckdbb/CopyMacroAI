import pyautogui
from pynput import mouse
import time
import pyperclip

# --- Configuración ---
# Puedes ajustar este intervalo para cambiar la velocidad de escritura.
# Un valor más alto hará la escritura más lenta, uno más bajo más rápida.
VELOCIDAD_ESCRITURA = 0.03 # Segundos de pausa entre cada caracter

def escribir_como_macro():
    """
    Obtiene el contenido del portapapeles y lo "escribe" carácter por carácter,
    simulando una entrada manual o una macro.
    """
    try:
        contenido = pyperclip.paste()
        if not contenido:
            print("El portapapeles está vacío. Nada que escribir.")
            return

        print(f"Escribiendo '{contenido[:50]}...' (primeras 50 letras) como macro...")
        # pyautogui.typewrite escribe el texto carácter por carácter
        pyautogui.typewrite(contenido, interval=VELOCIDAD_ESCRITURA)
        print("Contenido escrito.")
    except pyperclip.PyperclipException:
        print("Error: No se pudo acceder al portapapeles. Asegúrate de tener pyperclip instalado y permisos.")
    except Exception as e:
        print(f"Ocurrió un error inesperado al escribir: {e}")

def on_click(x, y, button, pressed):
    """
    Función que se ejecuta cuando se detecta un clic del ratón.
    Activa la escritura de la macro al presionar el botón central.
    """
    if button == mouse.Button.middle and pressed:
        print(f"Botón central del ratón presionado en ({x}, {y}). Activando macro...")
        escribir_como_macro()

# --- Inicio del Programa ---
print("--- Script de Macro de Portapapeles ---")
print("Escuchando clics del ratón... Presiona el botón central (rueda) para activar la macro.")
print("Asegúrate de tener una ventana activa donde puedas escribir texto.")
print("Para detener el script, presiona Ctrl+C en la terminal.")

# Crea y arranca el "escuchador" del ratón
with mouse.Listener(on_click=on_click) as listener:
    listener.join()