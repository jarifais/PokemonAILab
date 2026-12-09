# ADR 0003 · Dependencias y compatibilidad

Revisión de metadatos upstream del 9 de diciembre de 2026.

## Base de las fases 0 y 1

| Componente | Rango o versión y compatibilidad | Licencia declarada y fuente |
| --- | --- | --- |
| CPython | `>=3.12,<3.15`. La biblioteca estándar cubre CLI, archivos, hashes y diagnósticos. | PSF y avisos de componentes incluidos. [Licencia de Python](https://docs.python.org/3.14/license.html) |
| PyBoy | `2.9.0`. Publica paquetes de Windows x64, macOS y Linux para CPython 3.12–3.14. El código usa su API pública de emulación sin interfaz gráfica. | LGPL-3.0-only. [Distribución 2.9.0](https://pypi.org/project/pyboy/2.9.0/) · [Licencia upstream](https://github.com/Baekalfen/PyBoy/blob/v2.9.0/LICENSE.md) |
| Setuptools | `>=80.9,<84`, solo para construcción del paquete. Se examinó la distribución `83.0.0`. | MIT. [Distribución 83.0.0](https://pypi.org/project/setuptools/83.0.0/) |
| pytest | `>=8.4.2,<10`, para pruebas. Se examinó la distribución `9.2.0`, que admite Python 3.10 y posteriores. | MIT. [Distribución 9.2.0](https://pypi.org/project/pytest/9.2.0/) |
| GitHub Actions | `actions/checkout` 7.0.1 y `actions/setup-python` 7.1.0, fijadas por commit. La matriz de CI cubre Windows y Linux con CPython 3.12–3.14. | MIT. [Licencia de checkout 7.0.1](https://github.com/actions/checkout/blob/v7.0.1/LICENSE) · [Licencia de setup-python 7.1.0](https://github.com/actions/setup-python/blob/v7.1.0/LICENSE) |

PyBoy declara NumPy, PySDL2 y pysdl2-dll como dependencias. En el entorno local se resolvieron NumPy 2.5.5, PySDL2 0.9.17 y pysdl2-dll 2.32.10. NumPy declara BSD-3-Clause, 0BSD, MIT, Zlib y CC0-1.0 para los componentes de esa distribución. PySDL2 declara dominio público y zlib. El empaquetado de pysdl2-dll declara MPL-2.0 y sus bibliotecas incluidas tienen avisos propios. El proyecto instala estas dependencias desde el gestor de paquetes. [Metadatos de PyBoy](https://github.com/Baekalfen/PyBoy/blob/v2.9.0/pyproject.toml) · [NumPy 2.5.5](https://pypi.org/project/numpy/2.5.5/) · [PySDL2 0.9.17](https://pypi.org/project/PySDL2/0.9.17/) · [pysdl2-dll 2.32.10](https://pypi.org/project/pysdl2-dll/2.32.10/)

El entorno de pruebas de Windows resolvió colorama 0.4.6 (BSD-3-Clause), iniconfig 2.3.1 (MIT), packaging 26.4 (Apache-2.0 o BSD-2-Clause), pluggy 1.7.0 (MIT) y Pygments 2.21.0 (BSD-2-Clause). [colorama](https://pypi.org/project/colorama/0.4.6/) · [iniconfig](https://pypi.org/project/iniconfig/2.3.1/) · [packaging](https://pypi.org/project/packaging/26.4/) · [pluggy](https://pypi.org/project/pluggy/1.7.0/) · [Pygments](https://pypi.org/project/Pygments/2.21.0/)

## Candidatos para fases posteriores

| Componente | Referencia y condición de adopción | Licencia declarada y fuente |
| --- | --- | --- |
| SQLite | Acceso mediante `sqlite3` de CPython. Se comprobarán la versión enlazada, las operaciones de backup y las migraciones en la fase 4. | Núcleo SQLite en dominio público. [Documentación de sqlite3](https://docs.python.org/3.14/library/sqlite3.html) · [Licencia de SQLite](https://sqlite.org/copyright.html) |
| OpenCV | `opencv-python-headless` 5.1.0.95 tiene wheels de Windows y Linux. Es candidato para visión local en la fase 2. Hay que validar el rango de NumPy, la instalación y las operaciones de imagen en el equipo. | Bibliotecas OpenCV de versiones 4.5 en adelante bajo Apache-2.0. El empaquetado y los componentes de cada wheel publican sus propias licencias. [Distribución headless](https://pypi.org/project/opencv-python-headless/5.1.0.95/) · [Licencia de OpenCV](https://opencv.org/license/) |
| Gymnasium | 1.4.0 declara Python ≥3.10 y un paquete independiente de plataforma. Se probará el contrato del entorno de aprendizaje en la fase 4. | MIT. [Distribución 1.4.0](https://pypi.org/project/gymnasium/1.4.0/) · [API de Gymnasium](https://gymnasium.farama.org/) |
| PyTorch | 2.15.0 publica wheels Windows x64 para CPython 3.12–3.14. El equipo debe validar un tensor en CPU y, si procede, el backend acelerado con el controlador local. | Proyecto principal BSD-3-Clause, con componentes y avisos que dependen del wheel. [Distribución 2.15.0](https://pypi.org/project/torch/2.15.0/) · [Matriz de compatibilidad](https://github.com/pytorch/pytorch/blob/main/RELEASE.md) · [Licencia](https://github.com/pytorch/pytorch/blob/main/LICENSE) |
| mGBA | La versión estable 0.10.5 ofrece binarios de Windows, Linux y macOS. El experimento de fase 8 elegirá una interfaz capaz de ejecutar y restaurar el núcleo sin GUI, con un programa sintético original. | MPL-2.0. [Distribución de mGBA](https://mgba.io/downloads.html) · [Licencia](https://github.com/mgba-emu/mgba/blob/master/LICENSE) |
| Modelos multimodales | Se seleccionarán cuando exista una tarea perceptiva o de planificación medible. La adopción exige verificar versión, pesos, licencia, compatibilidad del equipo y presupuesto. Las API requieren autorización del usuario. | Depende de la distribución o proveedor seleccionados. |
| Go-Explore | Referencia algorítmica para el diseño del archivo de estados en la fase 5. | Referencia bibliográfica. [Ecoffet y otros, *First return, then explore*](https://www.nature.com/articles/s41586-020-03157-9) |

Las versiones candidatas documentan la revisión de metadatos. Antes de incorporarlas se deberá resolver el conjunto de dependencias, verificarlo en un entorno limpio de las plataformas objetivo y registrar versiones, avisos y resultados. [Estado y resultados de las pruebas locales](../../PROJECT_STATE.md)
