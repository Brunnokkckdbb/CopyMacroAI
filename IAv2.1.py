import pyperclip
import pyautogui
import keyboard
import time
import google.generativeai as genai
import os
import tempfile
from PIL import Image, ImageTk, ImageGrab
import tkinter as tk

# Importar la excepción específica para errores de cuota
from google.api_core.exceptions import ResourceExhausted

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

# Variables para la selección de región con Tkinter
start_x, start_y = None, None
current_rect = None
screenshot_tk_img = None
screenshot_full_path = None
selection_coords = None # Almacenará (x1, y1, x2, y2) de la selección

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
            time.sleep(0.1) # Pequeña pausa para que el bucle de escritura detecte la bandera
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

    ia_operation_successful = False # Nueva bandera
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
        except ResourceExhausted: # ¡Captura específica para el error de cuota!
            print("\n[ERROR] Te quedaste sin tokens. Por favor, espera 24 horas o revisa tu plan API.")
            return # Salir de la función si no hay tokens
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
            ia_operation_successful = True # Marcar como exitosa la operación de IA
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
    finally:
        # Los mensajes de depuración se imprimen solo si la operación de la IA fue exitosa
        if ia_operation_successful:
            print("--- FIN Ctrl+Alt+C (copiar_a_ia) ---") 
        else:
            # Si no fue exitosa, simplemente salimos sin más mensajes de depuración.
            print("--- FIN Ctrl+Alt+C (copiar_a_ia) --- (Proceso terminado por error)")

# --- Funciones para la selección de región con Tkinter ---
def on_button_press(event, canvas, root):
    global start_x, start_y, current_rect
    start_x = canvas.canvasx(event.x)
    start_y = canvas.canvasy(event.y)

    if current_rect:
        canvas.delete(current_rect)
    current_rect = canvas.create_rectangle(start_x, start_y, start_x, start_y, outline='red', width=2)

def on_mouse_drag(event, canvas):
    global current_rect
    cur_x = canvas.canvasx(event.x)
    cur_y = canvas.canvasy(event.y)
    canvas.coords(current_rect, start_x, start_y, cur_x, cur_y)

def on_button_release(event, canvas, root):
    global start_x, start_y, selection_coords
    end_x = canvas.canvasx(event.x)
    end_y = canvas.canvasy(event.y)

    # Normalizar las coordenadas (asegurar que x1 < x2 y y1 < y2)
    x1 = min(start_x, end_x)
    y1 = min(start_y, end_y)
    x2 = max(start_x, end_x)
    y2 = max(start_y, end_y)

    selection_coords = (int(x1), int(y1), int(x2), int(y2))
    root.destroy() # Cerrar la ventana una vez que se suelta el botón

def select_region_gui(full_screenshot_path):
    global screenshot_tk_img, selection_coords
    selection_coords = None # Resetear la selección
    
    # Cargar la imagen completa de la captura
    img = Image.open(full_screenshot_path)
    
    # Crear la ventana de Tkinter
    root = tk.Tk()
    root.attributes('-fullscreen', True) # Hacer que la ventana ocupe toda la pantalla
    root.attributes('-alpha', 0.8) # Hacerla un poco transparente para ver el fondo

    canvas = tk.Canvas(root, cursor="cross", bg='grey')
    canvas.pack(fill=tk.BOTH, expand=True)

    # Preparar la imagen para Tkinter
    screenshot_tk_img = ImageTk.PhotoImage(img)
    canvas.create_image(0, 0, image=screenshot_tk_img, anchor="nw")

    canvas.bind("<ButtonPress-1>", lambda event: on_button_press(event, canvas, root))
    canvas.bind("<B1-Motion>", lambda event: on_mouse_drag(event, canvas))
    canvas.bind("<ButtonRelease-1>", lambda event: on_button_release(event, canvas, root))

    # Permite cerrar la ventana con ESC
    root.bind("<Escape>", lambda e: root.destroy())

    root.mainloop()

    # Importante: CERRAR la imagen PIL después de usarla con Tkinter
    img.close()
    return selection_coords

# --- FIN Funciones para la selección de región con Tkinter ---


def tomar_captura_y_enviar_a_ia():
    """
    Toma una captura de pantalla completa, permite al usuario seleccionar una región,
    la recorta, la envía a la IA con un pre-prompt fijo en el código,
    y deja la respuesta en el portapapeles.
    La respuesta de la IA espera ser pegada por la tecla F7.
    """
    global ia_respuesta_lista_para_pegar, escribiendo_macro, detener_escritura, screenshot_full_path

    print("\n--- INICIO Ctrl+Alt+S (tomar_captura_y_enviar_a_ia) ---")
    print(f"[DEBUG CAPTURA] Estado inicial: ia_respuesta_lista_para_pegar={ia_respuesta_lista_para_pegar}, escribiendo_macro={escribiendo_macro}")

    if escribiendo_macro:
        print("[ADVERTENCIA] No se puede iniciar una nueva operación de IA mientras una macro está escribiendo. Detenla primero con F7.")
        return

    temp_file = None # Para la imagen recortada
    img_to_send = None # La imagen final que se enviará a la IA (recortada)
    full_screenshot = None # Para la captura completa inicial
    reloaded_full_screenshot = None # Para la captura completa recargada para recortar
    image_for_prompt = None # Para la imagen que se abre específicamente para el prompt de la IA
    ia_operation_successful = False # Nueva bandera para el control de mensajes de depuración

    try:
        print("[Ctrl+Alt+S] Tomando captura de pantalla completa...")
        full_screenshot = ImageGrab.grab() 
        
        # Guarda la captura completa en un archivo temporal para que Tkinter la cargue
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file_obj:
            screenshot_full_path = temp_file_obj.name
            full_screenshot.save(screenshot_full_path)
        
        print(f"Captura de pantalla completa guardada temporalmente en: {screenshot_full_path}")
        
        print("[Ctrl+Alt+S] Selecciona la región de la pantalla que quieres capturar con el ratón...")
        selected_region_coords = select_region_gui(screenshot_full_path)

        if not selected_region_coords:
            print("[ADVERTENCIA] No se seleccionó ninguna región. Operación de captura cancelada.")
            return
        
        x1, y1, x2, y2 = selected_region_coords
        
        # Volver a cargar la captura completa para recortar la región seleccionada
        reloaded_full_screenshot = Image.open(screenshot_full_path)
        img_to_send = reloaded_full_screenshot.crop((x1, y1, x2, y2)) # Recorta la imagen

        # Guarda la imagen recortada en otro archivo temporal
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file_obj:
            temp_file = temp_file_obj.name
            img_to_send.save(temp_file)
        
        print(f"Región seleccionada guardada temporalmente en: {temp_file}")

        # --- AQUÍ DEFINIMOS EL PRE-PROMPT FIJO EN EL CÓDIGO ---
        # Puedes cambiar el texto dentro de las comillas para tu pre-prompt deseado.
        # Si lo dejas vacío como "", se usará solo el prompt base.
        pre_prompt = "Por favor, analiza el texto presente en la imagen y responde a cualquier pregunta que encuentres. Sé conciso."
        # Si prefieres que simplemente lea texto y responda preguntas sin una instrucción extra,
        # puedes cambiar la línea de arriba a:
        # pre_prompt = "" 
        
        # Abre la imagen recortada para enviar a la IA.
        image_for_prompt = Image.open(temp_file) 
        
        # El prompt base se mantiene, por si el pre_prompt se deja vacío
        base_prompt = """Por favor, analiza el texto presente en esta imagen.
        Si encuentras alguna pregunta, intenta responderla de forma concisa.
        Si no hay preguntas, describe brevemente el contenido de la imagen.
        """
        
        # Combina el pre-prompt con el prompt base.
        # Si pre_prompt está vacío, solo se usará base_prompt.
        final_prompt_text = f"{pre_prompt}\n{base_prompt}" if pre_prompt else base_prompt

        prompt_parts = [
            image_for_prompt,
            final_prompt_text
        ]
        
        print("\nEnviando imagen y prompt a la IA... Por favor, espera.")
        if pre_prompt:
            print(f"Pre-prompt fijo aplicado: \"{pre_prompt[:70]}{'...' if len(pre_prompt) > 70 else ''}\"")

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
        except ResourceExhausted: # ¡Captura específica para el error de cuota!
            print("\n[ERROR] Te quedaste sin tokens. Por favor, espera 24 horas o revisa tu plan API.")
            return # Salir de la función si no hay tokens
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
            
            ia_respuesta_lista_para_pegar = True # Activar la bandera para el pegado manual
            ia_operation_successful = True # Marcar como exitosa la operación de IA
            print(f"[DEBUG CAPTURA] ia_respuesta_lista_para_pegar configurado a TRUE. Ahora es {ia_respuesta_lista_para_pegar}")
            print(f"\n--- Respuesta completa de la IA (Lista en portapapeles) ---\n{respuesta_ia}\n----------------------------------")
            print("Ahora, presiona F7 para pegar la respuesta de la IA.")
        else:
            print("[ADVERTENCIA] La IA no devolvió una respuesta válida o la imagen fue bloqueada.")
            if response and response.prompt_feedback:
                print(f"Feedback del prompt de la IA: {response.prompt_feedback}")
            else:
                print("No se recibió feedback del prompt.")

    except Exception as e:
        print(f"[ERROR] Ocurrió un error inesperado al interactuar con la IA o el sistema de archivos/GUI: {e}")
        print("Asegúrate de tener conexión a internet, que la clave API sea válida, y que Pillow y Tkinter estén correctamente instalados.")
        print(f"Detalles del error: {e}")
    finally:
        # Cerrar explícitamente cualquier objeto Image de Pillow que pueda estar abierto
        # y eliminar los archivos temporales.

        # Estos mensajes de depuración solo se imprimen si la operación de la IA fue exitosa
        if ia_operation_successful:
            if image_for_prompt and isinstance(image_for_prompt, Image.Image):
                try:
                    image_for_prompt.close()
                    print("[DEBUG CAPTURA] Objeto de imagen de prompt_parts (image_for_prompt) cerrado.")
                except Exception as e:
                    print(f"[ADVERTENCIA] Error al cerrar objeto de imagen de image_for_prompt: {e}")

            if img_to_send and isinstance(img_to_send, Image.Image):
                try:
                    img_to_send.close()
                    print("[DEBUG CAPTURA] Objeto de imagen recortado cerrado.")
                except Exception as e:
                    print(f"[ADVERTENCIA] Error al cerrar objeto de imagen recortado: {e}")
            
            if reloaded_full_screenshot and isinstance(reloaded_full_screenshot, Image.Image):
                try:
                    reloaded_full_screenshot.close()
                    print("[DEBUG CAPTURA] Objeto de imagen completa recargado cerrado.")
                except Exception as e:
                    print(f"[ADVERTENCIA] Error al cerrar objeto de imagen completa recargado: {e}")

            if full_screenshot and isinstance(full_screenshot, Image.Image):
                try:
                    full_screenshot.close()
                    print("[DEBUG CAPTURA] Objeto de imagen completa inicial cerrado.")
                except Exception as e:
                    print(f"[ADVERTENCIA] Error al cerrar objeto de imagen completa inicial: {e}")


            if temp_file and os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                    print(f"[DEBUG CAPTURA] Archivo temporal recortado eliminado: {temp_file}")
                except Exception as e:
                    print(f"[ADVERTENCIA] No se pudo eliminar el archivo temporal recortado '{temp_file}': {e}")
            
            if screenshot_full_path and os.path.exists(screenshot_full_path):
                try:
                    os.remove(screenshot_full_path)
                    print(f"[DEBUG CAPTURA] Archivo temporal de captura completa eliminado: {screenshot_full_path}")
                except Exception as e:
                    print(f"[ADVERTENCIA] No se pudo eliminar el archivo temporal completo '{screenshot_full_path}': {e}")
        else:
            print("[INFO] Archivos temporales de captura limpiados (operación de IA no exitosa).")

    print("--- FIN Ctrl+Alt+S (tomar_captura_y_enviar_a_ia) ---")


if __name__ == "__main__":
    print("--- Script de Macros de Portapapeles e IA ---")
    print("El script está en ejecución. Puedes usar las siguientes combinaciones:")
    print(" - F7: ")
    print("   - Si recibiste una respuesta de la IA (por Ctrl+Alt+C o Ctrl+Alt+S): Pegará esa respuesta.")
    print("   - Si no: Escribirá el contenido actual del portapapeles como macro. Puedes presionar nuevamente F7 para interrumpirlo.")
    print(" - Ctrl + Alt + C: Copia el texto seleccionado, lo envía a la IA y escribe 'Y' (la respuesta espera ser pegada con F7).")
    print(" - Ctrl + Alt + S: Te permite seleccionar una región de la pantalla (usando el ratón), toma una captura de esa región, la envía a la IA para analizarla y deja la respuesta en el portapapeles (la respuesta espera ser pegada con F7).")
    print("\nPara detener el script, presiona Ctrl + C en la terminal o la tecla ESC.")
    
    keyboard.add_hotkey('ctrl+alt+c', copiar_a_ia, suppress=True)
    keyboard.add_hotkey('ctrl+alt+s', tomar_captura_y_enviar_a_ia, suppress=True)
    keyboard.add_hotkey('f7', activar_accion_principal, suppress=True)
    
    try:
        keyboard.wait('esc') # Espera la tecla ESC para salir
    except KeyboardInterrupt:
        print("\nScript detenido por el usuario (Ctrl+C).")
    finally:
        print("Script finalizado.")