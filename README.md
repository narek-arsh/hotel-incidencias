# Gestión de incidencias para hoteles (prototipo)

**[Probar la demo](https://hotel-incidencias.narek.es/)** · sin registro, con datos ficticios · *Live demo, no sign-up* · *Demo sem cadastro*

![Huésped y personal a la vez: el aviso llega al panel](docs/demo.png)

| Huésped, desde el QR | Ficha de una incidencia |
|---|---|
| <img src="docs/huesped.png" alt="Página del huésped en el móvil" width="240"> | <img src="docs/detalle.png" alt="Prioridad, estado, nota y conversación" width="520"> |

- QR por habitación: el huésped avisa sin instalar nada ni crear cuenta
- Cuatro perfiles con permisos distintos y avisos en tiempo real
- Español, inglés y portugués de Brasil
- Sesión en cookie `HttpOnly`, política de contenido (CSP) y freno a quien prueba contraseñas
- Pruebas de API y de navegador, sobre SQLite y PostgreSQL

Hecho con ayuda de IA (Claude Code).

[Español](#español) · [English](#english) · [Português](#português)

---

## Español

Prototipo de una herramienta de incidencias y limpieza para un hotel. El huésped escanea el QR de su habitación, elige qué necesita (puerta, fontanería, toallas, limpieza…) en su idioma y puede añadir una foto, sin instalar nada ni crear cuenta. El personal lo recibe en su panel y, si se activan, por notificación en el móvil: gobernanta o administración asignan la tarea (por ejemplo, a una camarera) y la marcan como hecha. El huésped ve en todo momento el estado de sus solicitudes.

**Qué incluye**

- Enlace y QR por habitación, sin cuenta: la página del huésped (`/h/<token>`).
- Cuatro perfiles con permisos distintos: administrador, gobernanta, mantenimiento y limpiadora. Cada uno ve solo lo suyo: mantenimiento no ve la limpieza, la limpiadora solo lo asignado a ella.
- Estados (recibido, asignado, en curso, esperando material, resuelto), prioridad, notas y comentarios internos, con historial de cambios.
- Notificaciones al móvil (Firebase). Las listas del personal se actualizan solas al momento (WebSocket), con un refresco cada 30 segundos por si se pierde un aviso.
- Freno a quien prueba contraseñas: tras 5 fallos seguidos, ese usuario espera 15 minutos o a que el administrador le ponga una nueva.
- Fotos de la incidencia (Cloudinary) y alta de habitaciones y usuarios desde el panel.
- Aplicación web instalable en el móvil (PWA).

**Cómo está hecho:** FastAPI + SQLAlchemy, PostgreSQL (o SQLite para probar), migraciones con Alembic y una interfaz web en HTML y JavaScript sin framework, separada por temas en `pwa/js` y `pwa/css`. Las contraseñas van con bcrypt. La sesión es un JWT que la web guarda en una cookie `HttpOnly`, y una política de contenido (CSP) impide ejecutar código escrito dentro de la página.

**Probarlo en local**

```
pip install -r requirements.txt
```

Crea un archivo `.env` a partir de `.env.example` (lo único obligatorio es `SECRET_KEY`) y arranca:

```
python -m uvicorn main:app --reload
```

Abre `http://localhost:8000`. En el primer arranque se crea el usuario `admin` y **su contraseña aparece una sola vez en la consola**; cámbiala al entrar. Desde el panel creas habitaciones (cada una trae su enlace de huésped) y el resto de usuarios. Sin `DATABASE_URL` usa un archivo SQLite local.

**Base de datos.** Al arrancar se aplican solas las migraciones pendientes (carpeta `migraciones/`). Si cambias los modelos, crea una nueva con `python -m alembic revision --autogenerate -m "qué cambia"` y revísala.

**Notificaciones al móvil (opcional).** Hacen falta tus propios datos de Firebase: la cuenta de servicio en `FIREBASE_CREDENTIALS_JSON` y, en `pwa/js/panel/notificaciones.js` y `pwa/firebase-messaging-sw.js`, los valores de la web de tu proyecto en lugar de los que empiezan por `TU_`. Mientras no estén, el botón de activar avisa de que falta configurarlo y el resto de la aplicación funciona igual.

**Idiomas.** Todas las pantallas están en español, inglés y portugués de Brasil, y se abren en el idioma del navegador (inglés si no es ninguno de los tres). Se puede cambiar a mano. Las notificaciones push se envían solo en español.

**Modo demo (opcional).** Con `MODO_DEMO=1` se entra eligiendo un perfil, sin contraseña, y cada visitante tiene su propio hotel ficticio: un archivo SQLite aparte que se borra tras 30 minutos sin uso (`app/demo.py`). No usa la base de `DATABASE_URL`, ni Cloudinary, ni Firebase, ni el traductor. Las demos se pierden al reiniciar y hace falta una sola instancia. No lo actives en un hotel de verdad.

**Pruebas:** `pip install -r requirements-dev.txt` y `python -m unittest -v`. Parte de ellas abre la web en un navegador (Playwright) y la usa como una persona: sirve el Chrome o Edge del equipo, o `python -m playwright install chromium`. Usan una base de datos temporal y cubren acceso y permisos, el flujo del huésped, la asignación, los cambios de estado, el límite de peticiones y las migraciones. Por defecto van con SQLite; con `TEST_DATABASE_URL` apuntando a un servidor PostgreSQL crean allí una base nueva y la borran al terminar. En GitHub se pasan en las dos. Una de ellas también comprueba que no se cuele ninguna clave ni dirección real en el repositorio.

**Límites (es un prototipo)**

- Las notificaciones al móvil y el guardado de fotos en Cloudinary dependen de cuentas externas y no están cubiertos por las pruebas (la comprobación de las fotos, sí).
- Fotos: JPG, PNG o WebP de hasta 10 MB. Se guarda una copia nueva, sin metadatos ni contenido añadido.
- Con varias instancias, un aviso en tiempo real solo llega a las pantallas conectadas a la misma; las demás lo ven en el refresco de 30 segundos.
- El límite de peticiones del huésped es por habitación (15 cada 10 minutos).
- El botón «traducir» y la nota para el cliente envían su texto a un servicio gratuito externo (MyMemory). Para uso real conviene sustituirlo por un servicio con contrato de tratamiento de datos.
- Datos de ejemplo: el nombre «Hotel Demo», el logo y los textos son genéricos.

---

## English

Prototype of a maintenance and housekeeping tool for a hotel. The guest scans the QR code in their room, picks what they need (door, plumbing, towels, cleaning…) in their own language and can add a photo, with nothing to install and no account. Staff get it in their panel and, if enabled, as a phone notification: the head housekeeper or an admin can assign the task (for example to a housekeeper) and mark it as done. The guest can see the status of their requests at any time.

**What it includes**

- A link and QR code per room, no account needed: the guest page (`/h/<token>`).
- Four roles with different permissions: admin, head housekeeper, maintenance and housekeeper. Each sees only their own work: maintenance does not see cleaning, a housekeeper only sees what is assigned to them.
- Statuses (received, assigned, in progress, waiting for material, resolved), priority, notes and internal comments, with a change history.
- Mobile notifications (Firebase). Staff lists update by themselves right away (WebSocket), with a refresh every 30 seconds in case an event is missed.
- Password guessing is limited: after 5 failures in a row, that user waits 15 minutes or until the admin sets a new password.
- Photos on each issue (Cloudinary) and room and user management from the panel.
- A web app that installs on the phone (PWA).

**How it is built:** FastAPI + SQLAlchemy, PostgreSQL (or SQLite for trying it out), Alembic migrations and a web interface in plain HTML and JavaScript, split by topic in `pwa/js` and `pwa/css`. Passwords use bcrypt. The session is a JWT that the web app keeps in an `HttpOnly` cookie, and a content security policy (CSP) stops code written into the page from running.

**Try it locally**

```
pip install -r requirements.txt
```

Create a `.env` file from `.env.example` (only `SECRET_KEY` is required) and start it:

```
python -m uvicorn main:app --reload
```

Open `http://localhost:8000`. On first start the `admin` user is created and **its password is printed once in the console**; change it when you log in. From the panel you create rooms (each comes with its guest link) and the rest of the users. Without `DATABASE_URL` it uses a local SQLite file.

**Database.** Pending migrations (in `migraciones/`) are applied automatically at startup. If you change the models, create a new one with `python -m alembic revision --autogenerate -m "what changes"` and review it.

**Mobile notifications (optional).** You need your own Firebase details: the service account in `FIREBASE_CREDENTIALS_JSON` and, in `pwa/js/panel/notificaciones.js` and `pwa/firebase-messaging-sw.js`, your project's web values in place of the ones starting with `TU_`. Until then the enable button says it is not configured and the rest of the app works the same.

**Languages.** Every screen is available in Spanish, English and Brazilian Portuguese, and opens in the browser's language (English if it is none of the three). It can also be changed by hand. Push notifications are sent in Spanish only.

**Demo mode (optional).** With `MODO_DEMO=1` visitors pick a role and get in without a password, and each one has their own fictional hotel: a separate SQLite file, deleted after 30 minutes without use (`app/demo.py`). It does not use the `DATABASE_URL` database, Cloudinary, Firebase or the translator. Demos are lost on restart and it needs a single instance. Do not enable it for a real hotel.

**Tests:** `pip install -r requirements-dev.txt` and `python -m unittest -v`. Some of them open the site in a browser (Playwright) and use it as a person would: your own Chrome or Edge will do, or `python -m playwright install chromium`. They use a temporary database and cover access and permissions, the guest flow, assignment, status changes, the rate limit and the migrations. They run on SQLite by default; with `TEST_DATABASE_URL` pointing to a PostgreSQL server they create a new database there and drop it at the end. On GitHub they run on both. One of them also checks that no real key or address slips into the repository.

**Limits (this is a prototype)**

- Mobile notifications and storing photos in Cloudinary depend on external accounts and are not covered by the tests (photo checking is).
- Photos: JPG, PNG or WebP up to 10 MB. A fresh copy is stored, without metadata or added content.
- With several instances, a real-time event only reaches screens connected to the same one; the rest see it on the 30-second refresh.
- The guest rate limit is per room (15 requests every 10 minutes).
- The “translate” button and the note for the guest send their text to a free external service (MyMemory). For real use, replace it with a service under a data-processing agreement.
- Sample data: the name “Hotel Demo”, the logo and the texts are generic.

---

## Português

Protótipo de uma ferramenta de ocorrências e limpeza para um hotel. O hóspede lê o QR do quarto, escolhe do que precisa (porta, encanamento, toalhas, limpeza…) no seu idioma e pode adicionar uma foto, sem instalar nada nem criar conta. A equipe recebe a solicitação no painel e, se estiver ativado, por notificação no celular: a governanta ou a administração atribuem a tarefa (por exemplo, a uma camareira) e a marcam como concluída. O hóspede vê a qualquer momento o status das suas solicitações.

**O que inclui**

- Link e QR por quarto, sem conta: a página do hóspede (`/h/<token>`).
- Quatro perfis com permissões diferentes: administrador, governanta, manutenção e camareira. Cada um vê só o que é seu: a manutenção não vê a limpeza, a camareira só vê o que foi atribuído a ela.
- Status (recebido, atribuído, em andamento, aguardando material, resolvido), prioridade, notas e comentários internos, com histórico de alterações.
- Notificações no celular (Firebase). As listas da equipe se atualizam sozinhas na hora (WebSocket), com uma atualização a cada 30 segundos caso algum aviso se perca.
- Limite para quem tenta adivinhar senhas: após 5 erros seguidos, esse usuário espera 15 minutos ou até o administrador definir uma nova.
- Fotos da ocorrência (Cloudinary) e criação de quartos e usuários pelo painel.
- Aplicação web instalável no celular (PWA).

**Como foi feito:** FastAPI + SQLAlchemy, PostgreSQL (ou SQLite para testar), migrações com Alembic e uma interface web em HTML e JavaScript simples, separada por temas em `pwa/js` e `pwa/css`. As senhas usam bcrypt. A sessão é um JWT que a aplicação guarda em um cookie `HttpOnly`, e uma política de conteúdo (CSP) impede a execução de código escrito dentro da página.

**Testar localmente**

```
pip install -r requirements.txt
```

Crie um arquivo `.env` a partir de `.env.example` (só `SECRET_KEY` é obrigatória) e inicie:

```
python -m uvicorn main:app --reload
```

Abra `http://localhost:8000`. Na primeira inicialização é criado o usuário `admin` e **a senha dele aparece uma única vez no console**; troque-a ao entrar. No painel você cria os quartos (cada um já vem com seu link de hóspede) e os demais usuários. Sem `DATABASE_URL`, usa um arquivo SQLite local.

**Banco de dados.** Ao iniciar, as migrações pendentes são aplicadas automaticamente (pasta `migraciones/`). Se você alterar os modelos, crie uma nova com `python -m alembic revision --autogenerate -m "o que muda"` e revise-a.

**Notificações no celular (opcional).** Você precisa dos seus próprios dados do Firebase: a conta de serviço em `FIREBASE_CREDENTIALS_JSON` e, em `pwa/js/panel/notificaciones.js` e `pwa/firebase-messaging-sw.js`, os valores web do seu projeto no lugar dos que começam com `TU_`. Enquanto não estiverem lá, o botão de ativar avisa que falta configurar e o resto da aplicação funciona normalmente.

**Idiomas.** Todas as telas estão em espanhol, inglês e português do Brasil, e abrem no idioma do navegador (inglês se não for nenhum dos três). Também é possível trocar manualmente. As notificações push são enviadas apenas em espanhol.

**Modo demo (opcional).** Com `MODO_DEMO=1`, a pessoa entra escolhendo um perfil, sem senha, e cada visitante tem seu próprio hotel fictício: um arquivo SQLite separado que é apagado após 30 minutos sem uso (`app/demo.py`). Não usa o banco de `DATABASE_URL`, nem o Cloudinary, nem o Firebase, nem o tradutor. As demos se perdem ao reiniciar e é necessária uma única instância. Não ative em um hotel de verdade.

**Testes:** `pip install -r requirements-dev.txt` e `python -m unittest -v`. Alguns abrem o site em um navegador (Playwright) e o usam como uma pessoa: serve o Chrome ou o Edge do computador, ou `python -m playwright install chromium`. Usam um banco de dados temporário e cobrem acesso e permissões, o fluxo do hóspede, a atribuição, as mudanças de status, o limite de solicitações e as migrações. Por padrão usam SQLite; com `TEST_DATABASE_URL` apontando para um servidor PostgreSQL, criam nele um banco novo e o apagam no final. No GitHub rodam nos dois. Um deles também verifica se nenhuma chave ou endereço real ficou no repositório.

**Limites (é um protótipo)**

- As notificações no celular e o armazenamento de fotos no Cloudinary dependem de contas externas e não são cobertos pelos testes (a verificação das fotos, sim).
- Fotos: JPG, PNG ou WebP de até 10 MB. É salva uma cópia nova, sem metadados nem conteúdo adicionado.
- Com várias instâncias, um aviso em tempo real só chega às telas conectadas à mesma instância; as demais o veem na atualização de 30 segundos.
- O limite de solicitações do hóspede é por quarto (15 a cada 10 minutos).
- O botão “traduzir” e a mensagem para o hóspede enviam seu texto para um serviço gratuito externo (MyMemory). Para uso real, convém substituí-lo por um serviço com contrato de tratamento de dados.
- Dados de exemplo: o nome “Hotel Demo”, o logotipo e os textos são genéricos.
