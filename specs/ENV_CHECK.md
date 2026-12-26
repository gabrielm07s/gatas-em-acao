# Auditoria do ambiente local

Windows 11 Pro 10.0.26300, em 26/12/2026 às 13:58. Nada foi instalado por esta auditoria.

**Resumo:** Etapas B e C podem começar. A Etapa D está pronta para Windows, faltando baixar o `godot-cpp`. Para Android faltam quatro itens.

> Godot, Blender e SCons foram instalados neste mesmo dia, enquanto a auditoria corria. A primeira passada não os encontrou. Os dados abaixo são da segunda.

## 1. O que existe

| Ferramenta | Versão | Onde | Testado |
| --- | --- | --- | --- |
| Godot | 4.8 stable, sem .NET | winget, comandos `godot` e `godot_console` | Leu os 4 JSONs sem interface |
| `godot4` | Não existe | Usar `godot` | |
| Blender | 4.5.10 LTS | `C:\Program Files\Blender Foundation\Blender 4.5` | Importou e exportou 2 GLBs |
| Python | 3.14.10 (`python`) e 3.15.2 (`py`) | `%LOCALAPPDATA%` | |
| SCons | 4.11.1, só no Python 3.14 | `Python314\Scripts\scons.exe` | Achou o MSVC e gerou uma DLL |
| Git | 2.56.1, com Git LFS 3.8.1 | PATH | |
| CMake | 3.22.1 e outras, até 4.1.2 | Android SDK, fora do PATH | 4.1.2 responde |
| Ninja | 1.12.1 | Junto do CMake do SDK | Responde |
| Node.js | 26.14.0 | PATH | Roda o validador |
| JDK | Temurin 17.0.21, 21 e Oracle 26 | `JAVA_HOME` aponta para o 17 | |

## 2. Compiladores C++

| Compilador | Situação | Teste |
| --- | --- | --- |
| **MSVC** (`cl.exe`) | 19.52, toolset 14.52, Build Tools 2026 (18.13.2), Windows SDK 10.0.26100. Fora do PATH, o que é normal | DLL C++17 compilada |
| **Clang do Android NDK** | NDK 27.0.12077973 (Clang 18.0.1) e 27.1.12297006 (Clang 18.0.2) | `.so` arm64 compilado com o 27.1 |
| `clang++` para Windows | Não instalado | Dispensável |
| `g++` / MinGW | MSYS2 existe em `C:\msys64`, mas sem compilador | Dispensável |

**Escolha:** MSVC para Windows e Clang do NDK para Android.

## 3. Android

| Item | Pedido pela doc do Godot | Aqui | Falta |
| --- | --- | --- | --- |
| JDK | 17 | 17.0.21 | |
| Plataforma | android-36 | 36 e 37.0 | |
| platform-tools | sim | adb 37.0.3 | |
| cmdline-tools | latest | 24.0 | |
| CMake | 3.22.1 | 3.22.1 | |
| Build-tools | 36.1.0 | 35.0.0 e 36.0.0 | **36.1.0** |
| NDK | 29.0.14206865 | 27.0 e 27.1 | **29.0.14206865** |
| `ANDROID_HOME` | caminho do SDK | não definida | **definir** |
| Modelos de exportação do Godot 4.8 | sim | ausentes | **baixar pelo editor** |

## 4. O que instalar antes de cada etapa

### Etapa B: personagens

Nada.

### Etapa C: cenários

Nada. Ver o alerta de GPU na seção 5.

### Etapa D: C++ e jogo

Windows: só o `godot-cpp`, como submódulo em `v2/core/godot-cpp`, compilado com `api_version=4.8`.

Android:

```powershell
& "$env:LOCALAPPDATA\Android\Sdk\cmdline-tools\latest\bin\sdkmanager.bat" "ndk;29.0.14206865" "build-tools;36.1.0"
```

```powershell
[Environment]::SetEnvironmentVariable('ANDROID_HOME', "$env:LOCALAPPDATA\Android\Sdk", 'User')
```

Modelos de exportação: no Godot, `Editor > Gerenciar Modelos de Exportação > Baixar e Instalar`. Depois, em `Configurações do Editor > Exportar > Android`, informar o SDK acima e o JDK 17.

O NDK 27 já instalado compila C++ para Android, mas a versão 29 é a que o Godot 4.8 pede. Usar a mesma evita diferença de biblioteca entre o motor e a extensão.

## 5. Alertas

- **`py` e `python` são versões diferentes.** O SCons só existe no 3.14. Usar `scons` ou `python -m SCons`. `py -m SCons` falha.
- **Terminais abertos antes da instalação** não enxergam `godot`, `blender` nem `scons`. Abrir um novo.
- **GPU integrada** (Intel UHD 630, i5-9600K, 32 GB de RAM). Serve para modelar e jogar no perfil planejado. Gerar lightmap e renderizar em Cycles será lento.
- **Disco:** 93 GB livres. É suficiente, mas os `.blend` e as texturas-fonte crescem rápido.

## 6. Como repetir

Num terminal novo:

```powershell
godot --version; blender --version; scons --version; python --version; git --version
```

```powershell
Get-ChildItem "$env:LOCALAPPDATA\Android\Sdk\ndk", "$env:LOCALAPPDATA\Android\Sdk\build-tools" -Name
```

## Fontes

- [Exportar para Android](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_android.html)
- [Compilar no Windows](https://docs.godotengine.org/en/stable/engine_details/development/compiling/compiling_for_windows.html)
- [godot-cpp](https://github.com/godotengine/godot-cpp)
