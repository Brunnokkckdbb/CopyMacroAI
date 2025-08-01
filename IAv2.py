import pyperclip
import pyautogui
import keyboard
import time
import google.generativeai as genai
import os
import tempfile
from PIL import Image # Importar Image de Pillow

# --- Configuración global de PyAutoGUI para reducir retrasos ---
pyautogui.PAUSE = 0.001

# --- CONFIGURACIÓN DE LA IA ---
# ¡Tu clave API de Gemini ha sido insertada aquí!
API_KEY = "xxxx" 

if not API_KEY:
    print("Error: La API_KEY no está configurada. Asegúrate de que la clave esté correctamente pegada en el código.")
    exit()

genai.configure(api_key=API_KEY)

generation_config = {
    "temperature": 0.7,
    "top_p": 1,
    "top_k": 1,
    "max_output_tokens": 1000,
}

# Usamos el mismo modelo, Gemini 1.5 Flash, que soporta entrada multimodal (texto e imagen)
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
    detener_escritura = False # Resetear la bandera al iniciar una nueva escritura

    for char in texto:
        if detener_escritura:
            print("\n[DEBUG] Escritura de macro INTERRUMPIDA por bandera.")
            break
        pyautogui.write(char)
        time.sleep(interval)
    else: # Este else se ejecuta si el bucle for termina sin un 'break'
        print("[DEBUG] Contenido escrito con éxito.")
    print("[DEBUG] 'escribiendo_macro' se establecerá a False fuera de esta función.")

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
            print("[DEBUG F7] Detectado: escribiendo_macro es TRUE. Solicitando interrupción.")
            detener_escritura = True
            time.sleep(0.1) # Pequeño retraso para que el bucle de escritura detecte la bandera
            escribiendo_macro = False # Ahora podemos resetearla con seguridad
            print(f"[DEBUG F7] Estado final (interrupción): ia_respuesta_lista_para_pegar={ia_respuesta_lista_para_pegar}, escribiendo_macro={escribiendo_macro}")
            return

        print(f"[DEBUG F7] escribiendo_macro es FALSE. Comprobando ia_respuesta_lista_para_pegar: {ia_respuesta_lista_para_pegar}")
        if ia_respuesta_lista_para_pegar:
            print("\n[F7] Pegando la respuesta de la IA del portapapeles...")
            print("[DEBUG F7] ia_respuesta_lista_para_pegar es TRUE. Procediendo a pegar IA.")
            pyautogui.hotkey('ctrl', 'v')
            print("Respuesta de la IA pegada con éxito.")
            ia_respuesta_lista_para_pegar = False
            print(f"[DEBUG F7] ia_respuesta_lista_para_pegar configurado a FALSE después de pegar IA.")
            print("Esperando la próxima pregunta con Ctrl+Alt+C, Ctrl+Alt+S o para activar macro/pegar con F7.")
        else:
            print("[DEBUG F7] ia_respuesta_lista_para_pegar es FALSE. Intentando escribir macro del portapapeles.")
            contenido = pyperclip.paste()
            if not contenido:
                print("El portapapeles está vacío. Nada que escribir como macro.")
                return

            print(f"\n[F7] Escribiendo el siguiente texto como macro: \"{contenido[:70]}{'...' if len(contenido) > 70 else ''}\"")
            escribiendo_macro = True
            escribir_caracter_por_caracter(contenido, VELOCIDAD_ESCRITURA)
            escribiendo_macro = False # Restablecer después de que la macro termine o sea interrumpida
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
            print("[ADVERTENCIA] No se pudo copiar ningún texto seleccionado. El portapapeles está vacío. Asegúrate de tener texto seleccionado.")
            return

        print(f"Texto copiado: \"{texto_seleccionado[:70]}{'...' if len(texto_seleccionado) > 70 else ''}\"")
        print("Enviando texto a la IA... Por favor, espera. Esto puede tardar unos segundos.")
        
        prompt = f"Por favor, analiza y da una respuesta concisa sobre el siguiente texto: {texto_seleccionado}"
        
        response = None
        try:
            response = model.generate_content(prompt)
            if response.prompt_feedback and response.prompt_feedback.block_reason:
                print(f"[ADVERTENCIA] La solicitud a la IA fue bloqueada. Razón: {response.prompt_feedback.block_reason.name}")
                print("Intenta con un texto diferente o revisa el contenido.")
                return
            if response.candidates and response.candidates[0].finish_reason:
                if response.candidates[0].finish_reason.name == "SAFETY":
                    print("[ADVERTENCIA] La respuesta de la IA fue bloqueada por razones de seguridad.")
                    return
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
            print("[ADVERTENCIA] La IA no devolvió una respuesta válida o el texto fue bloqueado.")
            if response and response.prompt_feedback:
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


def tomar_captura_y_enviar_a_ia():
    """
    Toma una captura de pantalla, la envía a la IA,
    luego copia la respuesta de la IA al portapapeles.
    La respuesta de la IA espera ser pegada por la tecla F7.
    """
    global ia_respuesta_lista_para_pegar, escribiendo_macro, detener_escritura

    print("\n--- INICIO Ctrl+Alt+S (tomar_captura_y_enviar_a_ia) ---")
    print(f"[DEBUG CAPTURA] Estado inicial: ia_respuesta_lista_para_pegar={ia_respuesta_lista_para_pegar}, escribiendo_macro={escribiendo_macro}")

    if escribiendo_macro:
        print("[ADVERTENCIA] No se puede iniciar una nueva operación de IA mientras una macro está escribiendo. Detenla primero con F7.")
        return

    temp_file = None
    img = None # Inicializamos img para asegurar que esté definida en finally
    try:
        print("[Ctrl+Alt+S] Tomando captura de pantalla...")
        # pyautogui.screenshot() retorna un objeto Image de Pillow directamente
        screenshot_image = pyautogui.screenshot()

        # Guarda la imagen en un archivo temporal
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file_obj:
            temp_file = temp_file_obj.name
            screenshot_image.save(temp_file)
        
        print(f"Captura de pantalla guardada temporalmente en: {temp_file}")
        
        # Cargar la imagen para la IA
        img = Image.open(temp_file) # Abre el archivo aquí

        print("Enviando captura de pantalla a la IA para análisis... Por favor, espera.")
        
        # El prompt inicial puede ser genérico o puedes añadirle un texto fijo
        prompt_parts = [
            img,
            "Por favor, analiza y describe concisamente lo que ves en esta imagen."
        ]
        
        response = None
        try:
            response = model.generate_content(prompt_parts)
            if response.prompt_feedback and response.prompt_feedback.block_reason:
                print(f"[ADVERTENCIA] La solicitud a la IA fue bloqueada. Razón: {response.prompt_feedback.block_reason.name}")
                print("Intenta con una imagen diferente o revisa el contenido.")
                return
            if response.candidates and response.candidates[0].finish_reason:
                if response.candidates[0].finish_reason.name == "SAFETY":
                    print("[ADVERTENCIA] La respuesta de la IA fue bloqueada por razones de seguridad.")
                    return
        except Exception as e:
            if "timeout" in str(e).lower() or "deadline" in str(e).lower():
                print(f"[ERROR] La solicitud a la IA puede haberse excedido el tiempo límite. "
                      f"Esto puede deberse a una conexión a internet lenta, una imagen compleja, "
                      f"o problemas temporales con el servicio de la IA. Detalles: {e}")
            else:
                print(f"[ERROR] Ocurrió un error al generar contenido con la IA desde la captura: {e}")
            return

        if response and response.text:
            respuesta_ia = response.text
            print(f"Respuesta de la IA recibida: \"{respuesta_ia[:70]}{'...' if len(respuesta_ia) > 70 else ''}\"")
            pyperclip.copy(respuesta_ia)
            print("Respuesta de la IA copiada al portapapeles.")
            
            # Aquí NO escribimos 'Y' automáticamente, ya que la captura no reemplaza la acción de copiar texto
            # Si se desea que también escriba 'Y', descomentar la siguiente línea:
            # pyautogui.write('Y')
            # time.sleep(0.1)

            ia_respuesta_lista_para_pegar = True # Activar la bandera para el pegado manual
            print(f"[DEBUG CAPTURA] ia_respuesta_lista_para_pegar configurado a TRUE. Ahora es {ia_respuesta_lista_para_pegar}")
            print(f"\n--- Respuesta completa de la IA (Lista en portapapeles) ---\n{respuesta_ia}\n----------------------------------")
            print("Ahora, presiona F7 para pegar la respuesta de la IA.")
        else:
            print("[ADVERTENCIA] La IA no devolvió una respuesta válida o la imagen fue bloqueada.")
            if response and response.prompt_feedback:
                print(f"Feedback del prompt de la IA: {response.prompt_feedback}")
            else:
                print("No se recibió feedback del prompt.")

    except pyautogui.PyAutoGUIException as e:
        print(f"[ERROR] Error al tomar la captura de pantalla: {e}")
        print("Asegúrate de tener los permisos necesarios para la captura de pantalla y que el entorno gráfico esté funcionando correctamente.")
    except Exception as e:
        print(f"[ERROR] Ocurrió un error inesperado al interactuar con la IA o el sistema de archivos: {e}")
        print("Asegúrate de tener conexión a internet y que la clave API es válida, y que la librería Pillow está instalada.")
        print(f"Detalles del error: {e}")
    finally:
        # Importante: CERRAR la imagen antes de intentar eliminar el archivo
        if img:
            img.close()
            print("[DEBUG CAPTURA] Objeto de imagen cerrado.")
        if temp_file and os.path.exists(temp_file):
            os.remove(temp_file) # Asegurarse de eliminar el archivo temporal
            print(f"[DEBUG CAPTURA] Archivo temporal eliminado: {temp_file}")
    print("--- FIN Ctrl+Alt+S (tomar_captura_y_enviar_a_ia) ---")


if __name__ == "__main__":
    print("--- Script de Macros de Portapapeles e IA ---")
    print("El script está en ejecución. Puedes usar las siguientes combinaciones:")
    print(" - F7: ")
    print("   - Si recibiste una respuesta de la IA (por Ctrl+Alt+C o Ctrl+Alt+S): Pegará esa respuesta.")
    print("   - Si no: Escribirá el contenido actual del portapapeles como macro. Puedes presionar nuevamente F7 para interrumpirlo.")
    print(" - Ctrl + Alt + C: Copia el texto seleccionado, lo envía a la IA y escribe 'Y' (la respuesta espera ser pegada con F7).")
    print(" - Ctrl + Alt + S: Toma una captura de pantalla, la envía a la IA para analizarla y deja la respuesta en el portapapeles (la respuesta espera ser pegada con F7).")
    print("\nPara detener el script, presiona Ctrl + C en la terminal o la tecla ESC.")
    
    keyboard.add_hotkey('ctrl+alt+c', copiar_a_ia, suppress=True)
    keyboard.add_hotkey('ctrl+alt+s', tomar_captura_y_enviar_a_ia, suppress=True) # Nuevo atajo de teclado
    keyboard.add_hotkey('f7', activar_accion_principal, suppress=True)
    
    try:
        keyboard.wait('esc') # Espera la tecla ESC para salir
    except KeyboardInterrupt:
        print("\nScript detenido por el usuario (Ctrl+C).")
    finally:
        print("Script finalizado.")