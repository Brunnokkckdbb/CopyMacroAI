import pyperclip
import pyautogui
import keyboard
import time
import google.generativeai as genai
from pynput import mouse # Nuevo import para el control del ratón

# --- CONFIGURACIÓN DE LA IA ---
# Tu clave API de Google Gemini (¡ya insertada!)
API_KEY = "xxxx"
genai.configure(api_key=API_KEY)

# Configuración del modelo de IA
generation_config = {
    "temperature": 0.7,
    "top_p": 1,
    "top_k": 1,
    "max_output_tokens": 1000,
}

# --- ATENCIÓN: LA SECCIÓN DE SAFETY_SETTINGS HA SIDO ELIMINADA ---
# --- Esta versión de la biblioteca (0.8.5) no soporta la sintaxis ---
# --- de safety_settings de la misma manera que las versiones más nuevas. ---
# --- Esto significa que el contenido generado por la IA no tendrá las ---
# --- restricciones de seguridad que se configurarían de otra forma. ---
# --- PROcede bajo tu propio riesgo. ---

# Se ha actualizado el nombre del modelo a 'gemini-1.5-flash' para usar la versión específica.
model = genai.GenerativeModel(
    model_name="gemini-1.5-flash", # ¡Modelo actualizado a la versión específica 'gemini-1.5-flash'!
    generation_config=generation_config,
    # No pasamos safety_settings porque la versión 0.8.5 no lo soporta con la sintaxis usada
)
# --- FIN CONFIGURACIÓN DE LA IA ---

# --- Configuración para la nueva función de escritura por macro ---
# Puedes ajustar este intervalo para cambiar la velocidad de escritura.
# Un valor más alto hará la escritura más lenta, uno más bajo más rápida.
VELOCIDAD_ESCRITURA = 0.03 # Segundos de pausa entre cada caracter

def escribir_como_macro():
    """
    Obtiene el contenido del portapapeles y lo "escribe" carácter por carácter,
    simulando una entrada manual o una macro, usando pyautogui.typewrite.
    """
    try:
        contenido = pyperclip.paste()
        if not contenido:
            print("El portapapeles está vacío. Nada que escribir.")
            return

        print(f"\n[Botón Central Ratón] Escribiendo el siguiente texto como macro: \"{contenido[:70]}{'...' if len(contenido) > 70 else ''}\"")
        
        # Usamos pyautogui.typewrite para simular la escritura carácter por carácter
        pyautogui.typewrite(contenido, interval=VELOCIDAD_ESCRITURA)
        print("Contenido escrito con éxito.")

    except pyperclip.PyperclipException as e:
        print(f"Error al acceder al portapapeles: {e}")
        print("Asegúrate de tener un programa de copiar/pegar como 'xclip' o 'xsel' en Linux, o que el servicio de portapapeles esté funcionando.")
    except Exception as e:
        print(f"Ocurrió un error inesperado al escribir como macro: {e}")

def on_click(x, y, button, pressed):
    """
    Función que se ejecuta cuando se detecta un clic del ratón.
    Activa la escritura de la macro al presionar el botón central.
    """
    if button == mouse.Button.middle and pressed:
        print(f"Botón central del ratón presionado en ({x}, {y}). Activando macro...")
        escribir_como_macro()

def copiar_a_ia():
    """
    Copia el texto seleccionado (simulando Ctrl+C), lo envía a la IA,
    y luego pega la respuesta de la IA en el portapapeles.
    La respuesta NO se escribe automáticamente, solo se copia al portapapeles.
    """
    try:
        print("\n[Ctrl+Alt+C] Copiando texto seleccionado...")
        # Simular Ctrl+C para copiar el texto seleccionado
        #pyautogui.hotkey('ctrl', 'c')
        time.sleep(0.5) # Dar tiempo al sistema para que el texto se copie al portapapeles
        
        texto_seleccionado = pyperclip.paste()
        
        if not texto_seleccionado:
            print("No se pudo copiar ningún texto seleccionado. El portapapeles está vacío.")
            return

        print(f"Texto copiado: \"{texto_seleccionado[:70]}{'...' if len(texto_seleccionado) > 70 else ''}\"")
        print("Enviando texto a la IA... Por favor, espera. Esto puede tardar unos segundos.")
        
        # Puedes modificar este prompt para que la IA realice una tarea específica (resumir, traducir, etc.)
        prompt = f"Por favor, analiza y da una respuesta concisa sobre el siguiente texto: {texto_seleccionado}"
        
        try:
            # Generar contenido con la IA. Se ha eliminado 'timeout' para la versión 0.8.5.
            response = model.generate_content(prompt)
        except Exception as e:
            # El manejo de errores de timeout genérico aún es útil si la conexión falla.
            if "timeout" in str(e).lower() or "deadline" in str(e).lower():
                print(f"Error: La solicitud a la IA puede haberse excedido el tiempo límite. "
                      f"Esto puede deberse a una conexión a internet lenta, un texto de entrada muy largo, "
                      f"o problemas temporales con el servicio de la IA. Detalles: {e}")
            else:
                print(f"Ocurrió un error al generar contenido con la IA: {e}")
            return # Sale de la función si hay un error en la generación

        if response and response.text:
            respuesta_ia = response.text
            print(f"Respuesta de la IA recibida: \"{respuesta_ia[:70]}{'...' if len(respuesta_ia) > 70 else ''}\"")
            pyperclip.copy(respuesta_ia)
            print("Respuesta de la IA copiada al portapapeles. Puedes pegarla con Ctrl+V.")
            print(f"\n--- Respuesta completa de la IA ---\n{respuesta_ia}\n----------------------------------")
        else:
            print("La IA no devolvió una respuesta válida.")
            if response.prompt_feedback:
                print(f"Feedback del prompt de la IA: {response.prompt_feedback}")
            else:
                print("No se recibió feedback del prompt.")

    except pyperclip.PyperclipException as e:
        print(f"Error al acceder al portapapeles: {e}")
    except Exception as e:
        print(f"Ocurrió un error inesperado al interactuar con la IA: {e}")
        print("Asegúrate de tener conexión a internet y que la clave API es válida.")
        print(f"Detalles del error: {e}")


if __name__ == "__main__":
    print("--- Script de Macros de Portapapeles e IA ---")
    print("El script está en ejecución. Puedes usar las siguientes combinaciones:")
    print(" - Clic con el Botón Central del Ratón: Pega el contenido del portapapeles escribiéndolo.")
    print(" - Ctrl + Alt + C: Copia el texto seleccionado, lo envía a la IA y pone la respuesta en el portapapeles.")
    print("\nPara detener el script, presiona Ctrl + C en la terminal.")
    
    # Registra la combinación Ctrl+Alt+C para copiar, enviar a IA y pegar respuesta
    keyboard.add_hotkey('ctrl+alt+c', copiar_a_ia, suppress=True)
    
    # Mantiene el script en ejecución escuchando el ratón y el teclado
    # Se usa un Listener de pynput para el ratón y keyboard.wait para que el script no termine
    # Ambos pueden coexistir si el listener de pynput se ejecuta en un hilo.
    # Para simplificar y mantener la estructura original, usaremos un Listener de mouse en un hilo
    # y keyboard.wait para el hilo principal.

    listener = mouse.Listener(on_click=on_click)
    listener.start() # Inicia el listener del ratón en un hilo separado
    
    # Mantiene el script en ejecución escuchando las teclas para Ctrl+C
    try:
        keyboard.wait('esc') # Esto espera por la tecla 'esc' para salir limpiamente
    except KeyboardInterrupt:
        print("\nScript detenido por el usuario (Ctrl+C).")
    finally:
        listener.stop() # Asegura que el listener del ratón se detenga al salir
        listener.join()
    print("Script finalizado.")