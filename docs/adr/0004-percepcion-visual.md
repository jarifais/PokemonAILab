# ADR 0004 · Corpus privado y evaluación de percepción

## Datos y criterios

Una sesión nueva o una ubicación nueva se asigna a una sola partición. Cada entrada conserva sesión, ubicación, fotograma, escena y archivo RGB888. El cargador rechaza duplicados exactos y cruces de firmas perceptuales cercanas entre particiones. La firma de 128 bits usa comparaciones horizontales y verticales de luminancia y el umbral inicial es una distancia de Hamming de seis bits. Esta comprobación reduce fugas detectables y requiere además identificar correctamente las ubicaciones y revisar las escenas visualmente.

La percepción y el OCR consumen fotogramas RGB. El capturador crea una instancia en modo humano y registra botones virtuales y fotogramas. Las referencias, etiquetas, imágenes, métricas y pesos se conservan dentro del área privada de datos.

## Métodos

Se comparan el clasificador inicial de luminancia y contraste por regiones, patrones de intensidad y bordes, histogramas de textura y una CNN pequeña de dos convoluciones. Se añadió una variante exploratoria que reconoce terreno muy texturado cuando esa estructura aparece en toda la pantalla. La CNN selecciona pesos con el conjunto de validación. El seguimiento temporal confirma una escena después de observaciones consecutivas y se reinicia al retroceder.

El reconocimiento de entidades acepta referencias etiquetadas con recuadros. La evaluación empareja detecciones y anotaciones por categoría e intersección sobre unión. El OCR usa celdas de 8 × 8 calibradas con glifos propios del juego guardados localmente. Devuelve un carácter de sustitución para celdas ambiguas. El reconocimiento de objetos animados, escenas con poco contraste y fuentes o escalas distintas requiere más ejemplos y evaluación.

El clasificador opcional de terreno compara celdas de 8 × 8 y bloques de 16 × 16 empaquetados en la paleta de cuatro tonos de PyBoy. Las coincidencias no ambiguas votan la fase de la cuadrícula en pantalla. El lector conserva por separado la apariencia del terreno y las entidades calibradas. El desplazamiento visible tras una pulsación aporta evidencia de movimiento. Un desplazamiento nulo también puede corresponder a una cámara fija. Los ejemplos de laboratorio se revisan con OAM y VRAM y se importan como recortes RGB del entrenamiento.

Para este catálogo en CPU se reutiliza NumPy y su vista de ventanas deslizantes. Se comparó su interfaz con `matchTemplate` de OpenCV. OpenCV ofrece métricas de correlación y diferencias de plantilla y la serie actual se distribuye con licencia Apache 2.0. El método seleccionado reutiliza la operación de NumPy ya instalada y busca todas las firmas con un índice ordenado por tamaño. La versión instalada declara Python 3.12 o posterior y conserva el conjunto de licencias de sus componentes en los metadatos de distribución. OpenCV queda como alternativa sin medir localmente. [Ventanas de NumPy](https://numpy.org/doc/stable/reference/generated/numpy.lib.stride_tricks.sliding_window_view.html) · [Plantillas de OpenCV](https://docs.opencv.org/4.x/de/da9/tutorial_template_matching.html) · [Licencia de OpenCV](https://opencv.org/license/)

## Compatibilidad

NumPy se declara directamente para el tratamiento de imágenes. En Windows se verificó la distribución 2.5.5, ya usada por PyBoy. PyTorch se instala de forma opcional en el entorno de experimentación. En Python 3.12 funcionó la distribución 2.7.1+cu126 con una GTX 1060 de 6 GiB, controlador 581.57 y arquitectura `sm_61`. La prueba ejecutó convolución, retropropagación y sincronización. El benchmark también entrenó y evaluó la red en la GPU. Si falla la prueba de CUDA, el benchmark selecciona CPU.

[NumPy 2.5.5 y avisos](https://pypi.org/project/numpy/2.5.5/) · [Distribuciones oficiales de PyTorch](https://pytorch.org/get-started/previous-versions/) · [Licencia de PyTorch](https://github.com/pytorch/pytorch/blob/v2.7.1/LICENSE)
