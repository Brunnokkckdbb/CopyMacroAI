import pyperclip
import pyautogui
import keyboard
import time
import google.generativeai as genai
from pynput import mouse

# --- Configuración global de PyAutoGUI para reducir retrasos ---
pyautogui.PAUSE = 0.001

# --- CONFIGURACIÓN DE LA IA ---
# ¡Asegúrate de que esta clave API sea la CORRECTA y esté COMPLETA!
# Si sigue dando errores de clave no válida, genera una nueva en aistudio.google.com/app/apikey
API_KEY = "x-xxxx" # Reemplaza esto con tu clave real
genai.configure(api_key=API_KEY)

generation_config = {
    "temperature": 0.7,
    "top_p": 1,
    "top_k": 1,
    "max_output_tokens": 1000,
}

model = genai.GenerativeModel(
    model_name="gemini-1.5-flash",
    generation_config=generation_config,
)
# --- FIN CONFIGURACIÓN DE LA IA ---

# --- Configuración para la función de escritura por macro ---
VELOCIDAD_ESCRITURA = 0.001

# Variables de estado globales
ia_respuesta_lista_para_pegar = False
escribiendo_macro = False
detener_escritura = False

def escribir_caracter_por_caracter(texto, interval):
    """
    Escribe el texto carácter por carácter, con la posibilidad de ser interrumpido.
    """
    global detener_escritura
    detener_escritura = False

    for char in texto:
        if detener_escritura:
            print("\n[DEBUG] Escritura de macro INTERRUMPIDA por bandera.")
            break
        pyautogui.write(char)
        time.sleep(interval)
    else:
        print("[DEBUG] Contenido escrito con éxito.")

def activar_accion_principal():
    """
    Esta función manejará la lógica principal para la tecla F7.
    Si hay una respuesta de la IA lista, la pega.
    Si una macro está escribiendo, la interrumpe.
    Si no hay nada de lo anterior, inicia una macro de escritura.
    """
    global ia_respuesta_lista_para_pegar, escribiendo_macro, detener_escritura

    print("\n--- INICIO F7 (activar_accion_principal) ---")
    print(f"[DEBUG F7] Estado inicial: ia_respuesta_lista_para_pegar={ia_respuesta_lista_para_pegar}, escribiendo_macro={escribiendo_macro}")

    try:
        if escribiendo_macro:
            print("[DEBUG F7] Detectado: escribiendo_macro es TRUE.")
            detener_escritura = True
            escribiendo_macro = False
            print("\n[F7] Se ha solicitado la interrupción de la escritura de la macro.")
            print(f"[DEBUG F7] Estado final: ia_respuesta_lista_para_pegar={ia_respuesta_lista_para_pegar}, escribiendo_macro={escribiendo_macro}")
            return

        print(f"[DEBUG F7] escribiendo_macro es FALSE. Comprobando ia_respuesta_lista_para_pegar: {ia_respuesta_lista_para_pegar}")
        if ia_respuesta_lista_para_pegar:
            print("\n[F7] Pegando la respuesta de la IA del portapapeles...")
            print("[DEBUG F7] ia_respuesta_lista_para_pegar es TRUE. Procediendo a pegar IA.")
            pyautogui.hotkey('ctrl', 'v')
            print("Respuesta de la IA pegada con éxito.")
            ia_respuesta_lista_para_pegar = False
            print(f"[DEBUG F7] ia_respuesta_lista_para_pegar configurado a FALSE después de pegar IA.")
            print("Esperando la próxima pregunta con Ctrl+Alt+C o para activar macro/pegar con F7.")
        else:
            print("[DEBUG F7] ia_respuesta_lista_para_pegar es FALSE. Intentando escribir macro del portapapeles.")
            contenido = pyperclip.paste()
            if not contenido:
                print("El portapapeles está vacío. Nada que escribir como macro.")
                return

            print(f"\n[F7] Escribiendo el siguiente texto como macro: \"{contenido[:70]}{'...' if len(contenido) > 70 else ''}\"")
            escribiendo_macro = True
            escribir_caracter_por_caracter(contenido, VELOCIDAD_ESCRITURA)
            escribiendo_macro = False
            print(f"[DEBUG F7] Estado final después de macro: ia_respuesta_lista_para_pegar={ia_respuesta_lista_para_pegar}, escribiendo_macro={escribiendo_macro}")

    except pyperclip.PyperclipException as e:
        print(f"[ERROR] Error al acceder al portapapeles: {e}")
        print("Asegúrate de tener un programa de copiar/pegar como 'xclip' o 'xsel' en Linux, o que el servicio de portapapeles esté funcionando.")
    except Exception as e:
        print(f"[ERROR] Ocurrió un error inesperado al escribir/pegar: {e}")
    print("--- FIN F7 (activar_accion_principal) ---")

def copiar_a_ia():
    """
    Copia el texto seleccionado (simulando Ctrl+C), lo envía a la IA,
    luego copia la respuesta de la IA al portapapeles y escribe 'Y'.
    La respuesta de la IA espera ser pegada por la tecla F7.
    """
    global ia_respuesta_lista_para_pegar, escribiendo_macro, detener_escritura

    print("\n--- INICIO Ctrl+Alt+C (copiar_a_ia) ---")
    print(f"[DEBUG IA] Estado inicial: ia_respuesta_lista_para_pegar={ia_respuesta_lista_para_pegar}, escribiendo_macro={escribiendo_macro}")

    if escribiendo_macro:
        print("[ADVERTENCIA] No se puede iniciar una nueva operación de IA mientras una macro está escribiendo. Detenla primero con F7.")
        return

    try:
        print("[Ctrl+Alt+C] Copiando texto seleccionado...")
        pyautogui.hotkey('ctrl', 'c')
        time.sleep(0.5) # Pequeña pausa para asegurar que el texto se copie al portapapeles
        
        texto_seleccionado = pyperclip.paste()
        
        if not texto_seleccionado:
            print("[ADVERTENCIA] No se pudo copiar ningún texto seleccionado. El portapapeles está vacío.")
            return

        print(f"Texto copiado: \"{texto_seleccionado[:70]}{'...' if len(texto_seleccionado) > 70 else ''}\"")
        print("Enviando texto a la IA... Por favor, espera. Esto puede tardar unos segundos.")
        
        prompt = f"Por favor, analiza y da una respuesta concisa sobre el siguiente texto: {texto_seleccionado}"
        
        try:
            response = model.generate_content(prompt)
        except Exception as e:
            if "timeout" in str(e).lower() or "deadline" in str(e).lower():
                print(f"[ERROR] La solicitud a la IA puede haberse excedido el tiempo límite. "
                      f"Esto puede deberse a una conexión a internet lenta, un texto de entrada muy largo, "
                      f"o problemas temporales con el servicio de la IA. Detalles: {e}")
            else:
                print(f"[ERROR] Ocurrió un error al generar contenido con la IA: {e}")
            return

        if response and response.text:
            respuesta_ia = response.text
            print(f"Respuesta de la IA recibida: \"{respuesta_ia[:70]}{'...' if len(respuesta_ia) > 70 else ''}\"")
            pyperclip.copy(respuesta_ia)
            print("Respuesta de la IA copiada al portapapeles.")
            
            print("Escribiendo 'Y'...")
            pyautogui.write('Y')
            time.sleep(0.1) # Pequeña pausa después de escribir 'Y'

            ia_respuesta_lista_para_pegar = True # Activar la bandera para el pegado manual
            print(f"[DEBUG IA] ia_respuesta_lista_para_pegar configurado a TRUE. Ahora es {ia_respuesta_lista_para_pegar}")
            print(f"\n--- Respuesta completa de la IA (Lista en portapapeles) ---\n{respuesta_ia}\n----------------------------------")
            print("Ahora, presiona F7 para pegar la respuesta de la IA.")
        else:
            print("[ADVERTENCIA] La IA no devolvió una respuesta válida.")
            if response.prompt_feedback:
                print(f"Feedback del prompt de la IA: {response.prompt_feedback}")
            else:
                print("No se recibió feedback del prompt.")

    except pyperclip.PyperclipException as e:
        print(f"[ERROR] Error al acceder al portapapeles: {e}")
    except Exception as e:
        print(f"[ERROR] Ocurrió un error inesperado al interactuar con la IA: {e}")
        print("Asegúrate de tener conexión a internet y que la clave API es válida.")
        print(f"Detalles del error: {e}")
    print("--- FIN Ctrl+Alt+C (copiar_a_ia) ---")


if __name__ == "__main__":
    print("--- Script de Macros de Portapapeles e IA ---")
    print("El script está en ejecución. Puedes usar las siguientes combinaciones:")
    print(" - F7: ")
    print("   - Si recibiste una respuesta de la IA (por Ctrl+Alt+C): Pegará esa respuesta.")
    print("   - Si no: Escribirá el contenido actual del portapapeles como macro. Puedes presionar nuevamente F7 para interrumpirlo.")
    print(" - Ctrl + Alt + C: Copia el texto seleccionado, lo envía a la IA y escribe 'Y' (la respuesta espera ser pegada con F7).")
    print("\nPara detener el script, presiona Ctrl + C en la terminal.")
    
    keyboard.add_hotkey('ctrl+alt+c', copiar_a_ia, suppress=True)
    keyboard.add_hotkey('f7', activar_accion_principal, suppress=True)
    
    # El listener del ratón ya no se usa para acciones, pero se mantiene "vacío" para que no interfiera.
    listener = mouse.Listener(on_click=lambda x,y,b,p: None)
    listener.start()
    
    try:
        keyboard.wait('esc')
    except KeyboardInterrupt:
        print("\nScript detenido por el usuario (Ctrl+C).")
    finally:
        listener.stop()
        listener.join()
    print("Script finalizado.")