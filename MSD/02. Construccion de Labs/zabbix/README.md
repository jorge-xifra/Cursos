# Lab Zabbix: construcción del servidor

Servidor Zabbix compartido por todo el curso: cada alumno tiene su usuario, su host group y permisos para ver el trabajo de los demás sin poder tocarlo. Se usó en los labs de los Días 2 y 3 ([guías de alumno](../../03.%20Labs/Lab2-zabbix/)).

- **Versión:** Zabbix 7.0 LTS con Zabbix Agent 2, sobre Debian 13 (Trixie).
- **VM:** `zabbixmsd`, ~4 GB de RAM. Particiones: `/` 6 GB, `/var` 2,5 GB, `/srv` 30 GB.
- **Base de datos:** MariaDB, con los datos en `/srv/mysql` (ver paso 2).

Antes de arrancar, leé la sección [Dimensionamiento](#5-dimensionamiento-para-un-aula). Los valores por defecto de Zabbix no aguantan 30 alumnos, y los dos [incidentes](incidentes.md) de la cursada salieron de ahí.

---

## 1. Instalación

```bash
# Repositorio de Zabbix 7.0 para Debian 13
wget https://repo.zabbix.com/zabbix/7.0/debian/pool/main/z/zabbix-release/zabbix-release_latest_7.0+debian13_all.deb
sudo dpkg -i zabbix-release_latest_7.0+debian13_all.deb
sudo apt update

# MariaDB + server, frontend y agente
sudo apt install -y mariadb-server zabbix-server-mysql zabbix-frontend-php \
  zabbix-apache-conf zabbix-sql-scripts zabbix-agent2
```

Si `apt` se queja del locale (`Cannot set LC_CTYPE`), agregá `en_US.UTF-8` con `sudo dpkg-reconfigure locales`.

**Base de datos:**

```sql
-- sudo mysql -u root
CREATE DATABASE zabbix CHARACTER SET utf8mb4 COLLATE utf8mb4_bin;
CREATE USER 'zabbix'@'localhost' IDENTIFIED BY '<password>';
GRANT ALL PRIVILEGES ON zabbix.* TO 'zabbix'@'localhost';
SET GLOBAL log_bin_trust_function_creators = 1;
```

```bash
zcat /usr/share/zabbix-sql-scripts/mysql/server.sql.gz | \
  mysql --default-character-set=utf8mb4 -uzabbix -p zabbix
sudo mysql -u root -e "SET GLOBAL log_bin_trust_function_creators = 0;"
```

En `/etc/zabbix/zabbix_server.conf` poné `DBPassword=<password>` y arrancá:

```bash
sudo systemctl restart zabbix-server zabbix-agent2 apache2
sudo systemctl enable  zabbix-server zabbix-agent2 apache2
```

Terminá el asistente web en `http://<IP_ZABBIX>/zabbix/setup.php`.

## 2. Mover los datos de MariaDB a `/srv`

Debian deja los datos en `/var/lib/mysql`, y en esta VM `/var` tenía solo 2,5 GB. Con 30 alumnos generando historial, se llena en días. Conviene moverlo **recién instalado**, cuando todavía no hay datos:

```bash
sudo systemctl stop zabbix-server mariadb
sudo mkdir -p /srv/mysql
sudo rsync -av /var/lib/mysql/ /srv/mysql/
# En /etc/mysql/mariadb.conf.d/50-server.cnf:
#   datadir = /srv/mysql
sudo systemctl start mariadb zabbix-server
df -h /var /srv
```

Esto resolvió `/var`, pero `/srv` igual se llenó (ver el incidente del 20/09): mover el problema no es dimensionarlo.

## 3. Agente 2 y monitoreo del propio servidor

Se usa **Zabbix Agent 2** (Go) en lugar del agente clásico, porque trae plugins nativos para MySQL/MariaDB y Docker. Si ya tenías el clásico instalado:

```bash
sudo systemctl disable --now zabbix-agent && sudo apt purge -y zabbix-agent
sudo apt install -y zabbix-agent2
# Copiar Server, ServerActive y Hostname al nuevo /etc/zabbix/zabbix_agent2.conf
sudo systemctl enable --now zabbix-agent2
```

```ini
# /etc/zabbix/zabbix_agent2.conf (en las dos VMs)
Server=<IP_ZABBIX>
ServerActive=<IP_ZABBIX>
Hostname=Zabbix server        # o el nombre de la otra VM
Include=/etc/zabbix/zabbix_agent2.d/plugins.d/*.conf
```

Del lado del frontend no cambia nada: el puerto sigue siendo el 10050, la interfaz es de tipo "Agent" y el template "Linux by Zabbix agent" funciona igual.

**Apache (mod_status).** En Debian 13 viene habilitado y restringido a localhost, que alcanza porque el agente consulta desde la misma máquina. Verificalo con `curl -s http://127.0.0.1/server-status?auto` y linkeá el template **"Apache by Zabbix agent"** al host "Zabbix server". Los macros por defecto ya coinciden.

**MariaDB (plugin nativo de Agent 2).** Los alumnos pueden leer los macros del host, así que **las credenciales no van en macros**: van en una sesión con nombre dentro del agente.

```sql
CREATE USER IF NOT EXISTS 'zbx_monitor'@'localhost' IDENTIFIED BY '<password>';
GRANT REPLICATION CLIENT, PROCESS, SHOW DATABASES, SHOW VIEW, SLAVE MONITOR ON *.* TO 'zbx_monitor'@'localhost';
FLUSH PRIVILEGES;
```

```ini
# /etc/zabbix/zabbix_agent2.d/plugins.d/mysql.conf
Plugins.Mysql.Sessions.zbxmon.Uri=tcp://localhost:3306
Plugins.Mysql.Sessions.zbxmon.User=zbx_monitor
Plugins.Mysql.Sessions.zbxmon.Password=<password>
```

Reiniciá `zabbix-agent2` y probá con `sudo zabbix_agent2 -t mysql.ping[zbxmon]`, que tiene que devolver `1`. Después linkeá **"MySQL by Zabbix agent 2"** con el macro `{$MYSQL.DSN}=zbxmon`, y dejá vacíos `{$MYSQL.USER}` y `{$MYSQL.PASSWORD}`. MariaDB 11.8 en adelante necesita el permiso `SLAVE MONITOR`.

**Docker (en la VM de OTel).** Agregá el usuario `zabbix` al grupo `docker` (`sudo usermod -aG docker zabbix`), reiniciá `zabbix-agent2` y linkeá el template "Docker by Zabbix agent 2" al host. El discovery arma solo los items por contenedor: estado, CPU y memoria.

## 4. Alumnos: host groups, usuarios y permisos

Crear 40 usuarios con sus permisos desde la interfaz no escala. Se hizo con un script contra la API de Zabbix, [`scripts/zabbix_provision_alumnos.py`](scripts/zabbix_provision_alumnos.py), que arma este modelo:

| Elemento | Configuración |
|---|---|
| Host groups | `Curso/Base` (el servidor y la VM de OTel, solo lectura para todos) y `Curso/Alumnos/Alumno_XX`, uno por alumno |
| Usuarios | `Alumno_01` … `Alumno_40`, con contraseña aleatoria de 14 caracteres |
| Rol | `Alumno-Monitoreo`: tipo Admin, pero con Administration, Users y la configuración de host groups, discovery y maintenance ocultos |
| User groups | `Alumnos-Lectura-General` (Read sobre `Curso/Base`, `Curso/Alumnos` y todos los template groups) + `Alumno-<usuario>-RW` (Read-write solo sobre su subgrupo) |

Resultado: cada alumno ve el trabajo de todos, edita solo lo suyo y puede aplicar cualquier template sin modificarlo.

```bash
export ZABBIX_URL="http://<IP_ZABBIX>/zabbix/api_jsonrpc.php"
export ZABBIX_API_TOKEN="<token>"        # Users → API tokens
python3 zabbix_provision_alumnos.py --dry-run   # muestra qué crearía
python3 zabbix_provision_alumnos.py             # lo hace
```

- Es **idempotente**: busca por nombre antes de crear. Se puede volver a correr si se suma un alumno tarde o si se corta a mitad de camino.
- Lee los usuarios de un CSV con la columna `username` (por defecto `alumnos.csv`; se cambia con `ZABBIX_ROSTER_CSV`), y deja las contraseñas generadas en `credenciales_alumnos.csv`. **Repartilas y borrá ese archivo.** Nunca lo subas a un repo.

Otros scripts usados durante la cursada (en [`scripts/`](scripts/)). Los dos aceptan `--url`, y `--token` o usuario y contraseña:
- `zabbix_dar_lectura_total.py`: da permiso de lectura sobre **todos** los host groups a un user group (`--group "Alumnos"`).
- `zabbix_dashboards_publicos.py`: comparte todos los dashboards con un user group (`--share-group`) o los hace públicos (`--public`).

## 5. Dimensionamiento para un aula

Estos valores salieron de los [incidentes](incidentes.md). Aplicalos **antes** de la primera práctica:

| Parámetro | Default | Recomendado | Por qué |
|---|---|---|---|
| `CacheSize` | 32M | **256M** | Con 30 alumnos creando hosts, templates y reglas de LLD, el cache de configuración se llenó y el server quedó en un loop de crash durante 4 días |
| `ValueCacheSize`, `HistoryCacheSize`, `TrendCacheSize` | 8M | 64M | Mismo riesgo, todavía sin probar al límite |
| `LogFileSize` | 0 | **10** | Con 0, Zabbix delega la rotación a logrotate, nunca reabre el archivo y termina escribiendo en un inodo borrado (`/var` al 100%) |
| Housekeeping (Administration → Housekeeping) | Cada template trae su propio valor (31d / 365d) | "Override item history period" en **7d** y trends en **90d** | Sin esto, la base creció ~1 GB por día |
| Intervalo de los items de los alumnos | 1m | 5m | Divide por 5 el crecimiento de la base |

**Hacé la cuenta el primer día:** hosts × items ÷ intervalo. En 2026 fueron ~27 hosts × ~660 items a 1 minuto, unos 300 valores por segundo, alrededor de **1 GB por día**. Con 30 GB de disco, eso da un mes.

Otros consejos:
- **Configurá una notificación real** (por mail, por ejemplo) sobre los triggers internos del servidor: `zabbix[rcache,buffer,pused]` > 60% y espacio en disco. En los dos incidentes el trigger se disparó a tiempo y no avisó a nadie.
- **Cuidado con los templates de items HTTP agent** (por ejemplo, el de Proxmox) contra hosts que pueden estar apagados, como las máquinas de casa de los alumnos. No tienen la lógica de "host no disponible": cada item reintenta solo, para siempre, y llenan el log.
- **Tené en cuenta el costo de que todos monitoreen la misma máquina.** En la Actividad 2, cada alumno crea su host `Alumno_XX-Server` apuntando al propio servidor Zabbix, porque era el único disponible. Con 35 alumnos, el servidor se consultaba a sí mismo ~35 veces en paralelo, con el template Linux completo cada vez. Para la próxima edición, alternativas posibles: darle a cada alumno un objetivo propio (un contenedor o una VM chica), repartirlos entre pocos objetivos compartidos, o usar un template más liviano con intervalos más largos para esa actividad.
- Para deshabilitar hosts usá el frontend (o un Maintenance con "No data collection"), nunca un `UPDATE` directo a la base.
- `CacheSize` y los demás parámetros vienen comentados con `# ` (numeral + espacio), así que un `sed` ingenuo no los encuentra. Editá a mano o por número de línea.

## 6. Dictado del lab

Unos 90 minutos para ~40 alumnos, con una PC por alumno:

| Actividad | Tiempo | Nota para el docente |
|---|---|---|
| 1. Acceso y exploración | 15 min | Esperá a que ingresen todos antes de avanzar |
| 2. Crear un host | 20 min | El punto crítico es la IP y el puerto |
| 3. Ver métricas | 15 min | Buen momento para explicar qué es un template |
| 4. Web monitoring | 20 min | Si la red del aula bloquea HTTPS, usá `http://example.com` |
| 5. Trigger | 15 min | El error más común es el nombre del host en la expresión |
| 6. Históricos y alertas | 10 min | Discusión grupal |
| 7. Dashboard (opcional) | 15 min | Para los que terminan antes |
| 9. Docker (exploración) | 10 min | Solo lectura sobre `Curso/Base` |
| 10. MariaDB y Apache (exploración) | 10 min | Buen momento para hablar de credenciales y de por qué no van en macros visibles |

**Resultados esperados.** Cada alumno termina con un host `Alumno_XX-Server` en verde, con el template "Linux by Zabbix agent", un web scenario y un trigger como este:

```
avg(/Alumno_XX-Server/web.test.time[Web-Alumno_XX,Pagina principal,resp],5m)>2
```

El trigger tiene que usar el nombre exacto del escenario y del step. Para guiar a quienes se traben con la sintaxis, mostrales el "Expression constructor".

**Problemas frecuentes**

| Síntoma | Causa probable | Solución |
|---|---|---|
| Ícono ZBX en rojo | El agente no responde en esa IP o puerto | Verificar la IP y el puerto 10050, y el firewall (`ufw allow 10050/tcp`) |
| No aparecen datos en Latest data | El host es nuevo | Esperar 1 o 2 ciclos de polling (60-120 s) y verificar el template |
| *"Cannot evaluate expression"* en el trigger | Nombre de host, item o step incorrecto | Usar el Expression constructor |
| Web scenario en FAILED | El servidor no llega a la URL | Probar con `curl` desde el servidor, o usar `http` en vez de `https` |
| Botón para crear hosts deshabilitado | Falta el permiso de escritura | Revisar que el grupo `Alumno-<usuario>-RW` tenga R/W sobre su subgrupo |
| Trigger en "Unknown" | Todavía no hay datos para evaluarlo | Esperar más ciclos de polling |
| Items de Apache sin datos | `mod_status` deshabilitado o macros que no coinciden | `curl -s http://127.0.0.1/server-status?auto` |
| `mysql.ping` en 0 o items MySQL en "Not supported" | Credenciales mal en la sesión, o se completaron `{$MYSQL.USER}`/`{$MYSQL.PASSWORD}` | Revisar `mysql.conf` y dejar esos macros vacíos |
| Items de Docker en "Not supported" | El usuario `zabbix` no puede leer `docker.sock` | `sudo usermod -aG docker zabbix` y reiniciar `zabbix-agent2` |

## 7. Comandos de referencia

```bash
sudo systemctl status zabbix-server zabbix-agent2 apache2 mariadb
sudo tail -f /var/log/zabbix/zabbix_server.log
zabbix_get -s <IP_ZABBIX> -k agent.ping          # tiene que devolver 1
df -h /var /srv
sudo lsof +L1 | grep deleted                      # archivos borrados que siguen abiertos
sudo mysql zabbix -e "SELECT table_name, ROUND((data_length+index_length)/1024/1024/1024,2) GB
  FROM information_schema.tables WHERE table_schema='zabbix' ORDER BY GB DESC LIMIT 10;"
```

## Checklist antes de cada clase

- [ ] `zabbix-server` y `zabbix-agent2` corriendo en las dos VMs; el host "Zabbix server" en verde.
- [ ] Espacio libre en `/var` y `/srv`, y uso del configuration cache por debajo del 60%.
- [ ] Usuarios creados y credenciales repartidas.
- [ ] Hosts de alumnos muertos deshabilitados (no dejarlos acumular errores).
