# ---------------------------------------------------------
# Diseño Web
# Práctica 7: Enjambre de particulas
# ---------------------------------------------------------
# Autor:
# - Beltran Saucedo Axel Alejandro
# - Ceron Samperio Lizeth Montserrat
# - Higuera Pineda Angel Abraham
# Grupo: 4BV1
# Descripción: Implementación de PSO (Particle Swarm Optimization)
# utilizando una estrategia Multi-Start para evitar óptimos locales
# y penalización estática para el manejo de restricciones.
# ---------------------------------------------------------

# Importamos numpy para el manejo eficiente de vectores y matrices.
import numpy as np
# Importamos sys para acceder a valores máximos del sistema (float_info.max).
import sys


# --- 1. DEFINICIÓN DEL SISTEMA Y RESTRICCIONES ---

def funcion_objetiva(x):
    """
    Evalúa la calidad de una partícula (solución de diseño).
    Implementa la función de costo del reactor y penaliza si se violan las restricciones.

    :param x: Vector de variables de diseño [x1, x2, ..., x8]
    :return: Valor de costo penalizado (Fitness).
    """

    # 1. Cálculo de la Función Objetivo Original (Minimizar Costo)
    # Se basa en la ecuación de diseño económico del reactor.
    # Indices: x[0] -> x1, x[6] -> x7, etc.
    term1 = 0.4 * (x[0] ** 0.67) * (x[6] ** -0.67)
    term2 = 0.4 * (x[1] ** 0.67) * (x[7] ** -0.67)

    # f(x) = Costo de operación + Costo de inversión - Beneficios directos
    fx = term1 + term2 + 10 - x[0] - x[1]

    # 2. Evaluación de Restricciones (Inecuaciones g(x) <= 1)
    # Cada g(x) representa una limitación física o de seguridad del reactor.

    # Restricción lineal de proporciones.
    g1 = 0.0588 * x[4] * x[6] + 0.1 * x[0] - 1

    # Restricción lineal combinada.
    g2 = 0.0588 * x[5] * x[7] + 0.1 * x[0] + 0.1 * x[1] - 1

    # Restricción no lineal compleja (términos de potencia negativa).
    g3 = (4 * x[2] * (x[4] ** -1)) + (2 * (x[2] ** -0.71) * (x[4] ** -1)) + (0.0588 * (x[2] ** -1.3) * x[6]) - 1

    # Restricción no lineal simétrica a g3.
    g4 = (4 * x[3] * (x[5] ** -1)) + (2 * (x[3] ** -0.71) * (x[5] ** -1)) + (0.0588 * (x[3] ** -1.3) * x[7]) - 1

    # 3. Aplicación del Método de Penalización (Penalty Function)
    # Inicializamos la penalización en 0 (solución válida).
    penalty = 0
    # Definimos un peso muy alto para castigar severamente las violaciones.
    penalty_weight = 1000000.0

    # Si alguna g(x) > 0, la restricción se viola (debería ser <= 1, y restamos 1 arriba).
    # Se aplica una penalización cuadrática más un castigo base (+1000) para alejar al PSO de esa zona.
    if g1 > 0: penalty += (g1 ** 2) * penalty_weight + 1000
    if g2 > 0: penalty += (g2 ** 2) * penalty_weight + 1000
    if g3 > 0: penalty += (g3 ** 2) * penalty_weight + 1000
    if g4 > 0: penalty += (g4 ** 2) * penalty_weight + 1000

    # Retornamos el costo original más la penalización acumulada.
    return fx + penalty


def imprimir_reporte_restricciones(x):
    """
    Genera un desglose detallado del cumplimiento de cada restricción
    para la mejor solución encontrada. Útil para validación técnica.
    """
    # Recalculamos los valores de las restricciones sin el "-1" para ver el valor real.
    val_g1 = 0.0588 * x[4] * x[6] + 0.1 * x[0]
    val_g2 = 0.0588 * x[5] * x[7] + 0.1 * x[0] + 0.1 * x[1]
    val_g3 = (4 * x[2] * (x[4] ** -1)) + (2 * (x[2] ** -0.71) * (x[4] ** -1)) + (0.0588 * (x[2] ** -1.3) * x[6])
    val_g4 = (4 * x[3] * (x[5] ** -1)) + (2 * (x[3] ** -0.71) * (x[5] ** -1)) + (0.0588 * (x[3] ** -1.3) * x[7])

    print("\n--- VALIDACIÓN DE RESTRICCIONES (Límite: 1.0) ---")
    vals = [val_g1, val_g2, val_g3, val_g4]

    # Iteramos para imprimir el estado de cada una.
    for i, v in enumerate(vals):
        # Permitimos un margen de error minúsculo (1.0001) por punto flotante.
        estado = "OK" if v <= 1.0001 else "VIOLACIÓN"
        print(f"  Restricción {i + 1}: {v:.6f} <= 1.0  [{estado}]")


# --- 2. NÚCLEO DEL ALGORITMO PSO ---

def ejecutar_pso_una_vez(run_id):
    """
    Ejecuta el ciclo completo de vida del enjambre (Swarm).
    :param run_id: Identificador de la ejecución actual (para logs).
    :return: Tupla (mejor_valor_encontrado, mejor_posicion_encontrada).
    """

    # Configuración de Hiperparámetros del PSO
    Num_particulas = 150  # Tamaño de la población.
    Num_iteraciones = 400  # Criterio de parada por generaciones.
    Num_variables = 8  # Dimensiones del problema (x1...x8).

    # Límites del espacio de búsqueda (Restricciones de caja).
    min_bound, max_bound = 0.1, 10.0

    # Coeficientes de la Ecuación de Velocidad
    w = 0.7  # Inercia: Qué tanto conserva su velocidad anterior.
    c1 = 1.5  # Cognitivo: Qué tanto le atrae su mejor experiencia personal (pbest).
    c2 = 1.5  # Social: Qué tanto le atrae el líder del enjambre (gbest).

    # Inicialización de la Población (Vectorización con Numpy)
    # Generamos posiciones aleatorias uniformes dentro de los límites.
    posiciones = np.random.uniform(min_bound, max_bound, (Num_particulas, Num_variables))
    # Inicializamos velocidades en cero.
    velocidades = np.zeros((Num_particulas, Num_variables))

    # Inicialización de Memorias
    # Pbest (Personal Best): Inicialmente es la posición actual.
    pbest_pos = np.copy(posiciones)
    # Valor de Pbest: Inicializado al infinito para asegurar que cualquier valor real sea mejor.
    pbest_val = np.full(Num_particulas, sys.float_info.max)

    # Gbest (Global Best): Mejor solución histórica del enjambre.
    gbest_pos = np.zeros(Num_variables)
    gbest_val = sys.float_info.max

    # Ciclo Principal de Optimización (Generaciones)
    for l in range(Num_iteraciones):

        # 1. Evaluación de Fitness para cada partícula
        for i in range(Num_particulas):
            # Evaluamos la función objetivo.
            fitness = funcion_objetiva(posiciones[i])

            # 2. Actualización de la Memoria Personal (Pbest)
            if fitness < pbest_val[i]:
                pbest_val[i] = fitness
                pbest_pos[i] = posiciones[i]

                # 3. Actualización de la Memoria Global (Gbest)
                # Si el nuevo Pbest es mejor que el Gbest actual, actualizamos el líder.
                if fitness < gbest_val:
                    gbest_val = fitness
                    gbest_pos = np.copy(posiciones[i])

        # 4. Movimiento del Enjambre (Vectorizado para eficiencia)
        # Generamos vectores aleatorios r1 y r2 para estocasticidad [0, 1].
        r1 = np.random.random((Num_particulas, Num_variables))
        r2 = np.random.random((Num_particulas, Num_variables))

        # Ecuación de Velocidad: v(t+1) = w*v(t) + c1*r1*(pbest - x) + c2*r2*(gbest - x)
        velocidades = w * velocidades + c1 * r1 * (pbest_pos - posiciones) + c2 * r2 * (gbest_pos - posiciones)

        # Ecuación de Posición: x(t+1) = x(t) + v(t+1)
        posiciones = posiciones + velocidades

        # Restricción de Caja: Mantenemos las partículas dentro de [0.1, 10.0].
        # np.clip reemplaza valores fuera del rango con los límites.
        posiciones = np.clip(posiciones, min_bound, max_bound)

    # Retornamos el mejor resultado encontrado en esta ejecución.
    return gbest_val, gbest_pos


# --- 3. BLOQUE PRINCIPAL (MULTI-START) ---

def programa_Principal():
    print("=================================================")
    print("   Practica 7 --- Enjambre de particulas  ")
    print("=================================================")
    print("By:")
    print("- Beltran Saucedo Axel ALejandro ")
    print("- Ceron Samperio Lizeth Montserrat")
    print("- Higuera Pineda Angel Abraham\n")

    # Variables para almacenar el mejor resultado entre TODAS las ejecuciones.
    mejores_globales_val = sys.float_info.max
    mejores_globales_pos = []

    # Configuración de Multi-Start
    # Ejecutamos el algoritmo múltiples veces para aumentar la probabilidad
    # de encontrar el Óptimo Global y no estancarnos en locales.
    intentos = 50
    print(f"Iniciando secuencia de {intentos} ejecuciones para convergencia global...\n")

    # Bucle de ejecuciones independientes
    for i in range(intentos):
        # Ejecutamos una instancia completa de PSO.
        val, pos = ejecutar_pso_una_vez(i + 1)
        print(f"-> Ejecución {i + 1:03d}/{intentos}: Costo Mínimo = {val:.5f}")

        # Comparamos si esta ejecución fue mejor que las anteriores.
        if val < mejores_globales_val:
            mejores_globales_val = val
            mejores_globales_pos = pos

    # --- REPORTE DE RESULTADOS ---
    print("\n\n=================================================")
    print("               RESULTADOS ÓPTIMOS                ")
    print("=================================================")

    print(f"\nValor Mínimo Global (Costo): {mejores_globales_val:.5f}")

    print("\nVector de Variables de Diseño (X):")
    # Formateamos la impresión del array para que sea legible (4 decimales).
    print(np.array2string(mejores_globales_pos, formatter={'float_kind': lambda x: "%.4f" % x}))

    # Ejecutamos la validación técnica final sobre la mejor solución.
    imprimir_reporte_restricciones(mejores_globales_pos)
    print("\n=================================================")


# Punto de entrada del script.
if __name__ == "__main__":
    programa_Principal()