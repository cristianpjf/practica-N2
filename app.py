from flask import Flask, request, redirect, render_template, url_for, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'Unaclavesercreta'

# Agregar datetime al contexto de todos los templates
@app.context_processor
def inject_datetime():
    return {'datetime': datetime}

# Creacion de base de datos
def init_database():
    conn = sqlite3.connect('inventario_equipos.db')
    
    # Crear tabla equipos
    conn.execute('''
        CREATE TABLE IF NOT EXISTS equipos(
            id INTEGER PRIMARY KEY,
            nombre TEXT NOT NULL,
            estado TEXT NOT NULL,
            ubicacion TEXT NOT NULL
        )
    ''')
    
    # Crear tabla usuarios
    conn.execute('''
        CREATE TABLE IF NOT EXISTS usuarios(
            id INTEGER PRIMARY KEY,
            nombre TEXT NOT NULL,
            cargo TEXT NOT NULL
        )
    ''')
    
    # Crear tabla prestamos
    conn.execute('''
        CREATE TABLE IF NOT EXISTS prestamos(
            id INTEGER PRIMARY KEY,
            fecha_prestamo DATE NOT NULL,
            fecha_devolucion DATE,
            id_equipo INTEGER NOT NULL,
            id_usuario INTEGER NOT NULL,
            FOREIGN KEY (id_equipo) REFERENCES equipos(id),
            FOREIGN KEY (id_usuario) REFERENCES usuarios(id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("Base de datos de inventario creada exitosamente!")

init_database()

# funcion para conectar a la base de datos
def get_db_connection():
    conn = sqlite3.connect("inventario_equipos.db")
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/")
def index():
    return redirect(url_for('equipos'))

@app.route("/equipos")
def equipos():
    conn = get_db_connection()
    equipos = conn.execute('SELECT * FROM equipos').fetchall()
    conn.close()
    return render_template('equipos.html', equipos=equipos)

@app.route("/equipo/nuevo", methods=['GET','POST'])
def nuevo_equipo():
    if request.method == 'POST':
        nombre = request.form['nombre']
        estado = request.form['estado']
        ubicacion = request.form['ubicacion']
        
        conn = get_db_connection()
        conn.execute("INSERT INTO equipos (nombre, estado, ubicacion) VALUES (?,?,?)",
                     (nombre, estado, ubicacion))
        conn.commit()
        conn.close()
        flash('Equipo agregado correctamente', 'success')
        return redirect(url_for('equipos'))
    return render_template('form_equipo.html')

@app.route("/equipo/editar/<int:id>", methods=['GET','POST'])
def editar_equipo(id):
    conn = get_db_connection()
    equipo = conn.execute("SELECT * FROM equipos WHERE id = ?",(id,)).fetchone()
    if request.method == 'POST':
        nombre = request.form['nombre']
        estado = request.form['estado']
        ubicacion = request.form['ubicacion']
        conn.execute("UPDATE equipos SET nombre = ?, estado = ?, ubicacion = ? WHERE id = ?",
                     (nombre, estado, ubicacion, id))
        conn.commit()
        conn.close()
        flash('Equipo actualizado','success')
        return redirect(url_for('equipos'))
    return render_template('form_equipo.html', equipo=equipo)

@app.route("/equipo/eliminar/<int:id>")
def eliminar_equipo(id):
    conn = get_db_connection()
    conn.execute("DELETE FROM equipos WHERE id = ?",(id,))
    conn.commit()
    conn.close()
    flash('Equipo eliminado', 'success')
    return redirect(url_for('equipos'))

@app.route("/usuarios")
def usuarios():
    conn = get_db_connection()
    usuarios = conn.execute('SELECT * FROM usuarios').fetchall()
    conn.close()
    return render_template('usuarios.html', usuarios=usuarios)

@app.route("/usuario/nuevo", methods=['GET','POST'])
def nuevo_usuario():
    if request.method == 'POST':
        nombre = request.form['nombre']
        cargo = request.form['cargo']
        
        conn = get_db_connection()
        conn.execute("INSERT INTO usuarios (nombre, cargo) VALUES (?,?)",
                     (nombre, cargo))
        conn.commit()
        conn.close()
        flash('Usuario agregado correctamente', 'success')
        return redirect(url_for('usuarios'))
    return render_template('form_usuario.html')

@app.route("/usuario/editar/<int:id>", methods=['GET','POST'])
def editar_usuario(id):
    conn = get_db_connection()
    usuario = conn.execute("SELECT * FROM usuarios WHERE id = ?",(id,)).fetchone()
    if request.method == 'POST':
        nombre = request.form['nombre']
        cargo = request.form['cargo']
        conn.execute("UPDATE usuarios SET nombre = ?, cargo = ? WHERE id = ?",
                     (nombre, cargo, id))
        conn.commit()
        conn.close()
        flash('Usuario actualizado','success')
        return redirect(url_for('usuarios'))
    return render_template('form_usuario.html', usuario=usuario)

@app.route("/usuario/eliminar/<int:id>")
def eliminar_usuario(id):
    conn = get_db_connection()
    conn.execute("DELETE FROM usuarios WHERE id = ?",(id,))
    conn.commit()
    conn.close()
    flash('Usuario eliminado', 'success')
    return redirect(url_for('usuarios'))

@app.route("/prestamos")
def prestamos():
    conn = get_db_connection()
    prestamos = conn.execute(
        '''
        SELECT p.id, p.fecha_prestamo, p.fecha_devolucion,
               e.nombre as equipo, u.nombre as usuario
        FROM prestamos p 
        JOIN equipos e ON p.id_equipo = e.id
        JOIN usuarios u ON p.id_usuario = u.id
        ORDER BY p.fecha_prestamo DESC
        '''
    ).fetchall()
    conn.close()
    return render_template('prestamos.html', prestamos=prestamos)

@app.route("/prestamo/nuevo", methods=['GET','POST'])
def nuevo_prestamo():
    conn = get_db_connection()
    if request.method == 'POST':
        fecha_prestamo = request.form['fecha_prestamo']
        id_equipo = request.form['id_equipo']
        id_usuario = request.form['id_usuario']
        
        # Registrar el préstamo
        conn.execute(
            '''
            INSERT INTO prestamos (fecha_prestamo, id_equipo, id_usuario)
            VALUES (?,?,?)
            ''',(fecha_prestamo, id_equipo, id_usuario)
        )
        
        # Actualizar el estado del equipo a "En préstamo"
        conn.execute(
            '''
            UPDATE equipos SET estado = 'En préstamo' WHERE id = ?
            ''',(id_equipo,)
        )
        
        conn.commit()
        conn.close()
        flash('Préstamo registrado correctamente', 'success')
        return redirect(url_for('prestamos'))
    
    # Solo mostrar equipos disponibles
    equipos = conn.execute(
        '''
        SELECT id, nombre FROM equipos WHERE estado = 'Disponible'
        '''
    ).fetchall()
    usuarios = conn.execute(
        '''
        SELECT id, nombre FROM usuarios
        '''
    ).fetchall()
    conn.close()
    
    fecha_actual = datetime.now().strftime('%Y-%m-%d')
    return render_template('form_prestamo.html', equipos=equipos, usuarios=usuarios, fecha_actual=fecha_actual)

@app.route("/prestamo/devolver/<int:id>", methods=['GET','POST'])
def devolver_prestamo(id):
    conn = get_db_connection()
    if request.method == 'POST':
        fecha_devolucion = datetime.now().strftime('%Y-%m-%d')
        
        # Obtener el id_equipo antes de actualizar
        prestamo = conn.execute(
            'SELECT id_equipo FROM prestamos WHERE id = ?', (id,)
        ).fetchone()
        
        # Actualizar la fecha de devolución
        conn.execute(
            '''
            UPDATE prestamos SET fecha_devolucion = ? WHERE id = ?
            ''',(fecha_devolucion, id)
        )
        
        # Actualizar el estado del equipo a "Disponible"
        conn.execute(
            '''
            UPDATE equipos SET estado = 'Disponible' WHERE id = ?
            ''',(prestamo['id_equipo'],)
        )
        
        conn.commit()
        conn.close()
        flash('Equipo devuelto correctamente', 'success')
        return redirect(url_for('prestamos'))
    
    prestamo = conn.execute(
        '''
        SELECT p.*, e.nombre as equipo, u.nombre as usuario
        FROM prestamos p 
        JOIN equipos e ON p.id_equipo = e.id
        JOIN usuarios u ON p.id_usuario = u.id
        WHERE p.id = ?
        ''',(id,)
    ).fetchone()
    conn.close()
    return render_template('devolver_prestamo.html', prestamo=prestamo)

@app.route("/prestamo/eliminar/<int:id>")
def eliminar_prestamo(id):
    conn = get_db_connection()
    
    prestamo = conn.execute(
        'SELECT id_equipo, fecha_devolucion FROM prestamos WHERE id = ?', (id,)
    ).fetchone()
    
    if prestamo and not prestamo['fecha_devolucion']:
        conn.execute(
            'UPDATE equipos SET estado = "Disponible" WHERE id = ?', 
            (prestamo['id_equipo'],)
        )
    
    conn.execute("DELETE FROM prestamos WHERE id = ?",(id,))
    
    conn.commit()
    conn.close()
    flash('Préstamo eliminado', 'success')
    return redirect(url_for('prestamos'))

@app.route("/alertas")
def alertas():
    conn = get_db_connection()
    # Equipos no devueltos (préstamos sin fecha_devolucion)
    equipos_no_devueltos = conn.execute(
        '''
        SELECT p.id, p.fecha_prestamo, e.nombre as equipo, u.nombre as usuario
        FROM prestamos p 
        JOIN equipos e ON p.id_equipo = e.id
        JOIN usuarios u ON p.id_usuario = u.id
        WHERE p.fecha_devolucion IS NULL
        ORDER BY p.fecha_prestamo
        '''
    ).fetchall()
    conn.close()
    
    # Calcular días prestados
    equipos_con_dias = []
    for equipo in equipos_no_devueltos:
        fecha_prestamo = datetime.strptime(equipo['fecha_prestamo'], '%Y-%m-%d')
        dias_prestado = (datetime.now() - fecha_prestamo).days
        equipos_con_dias.append({
            'id': equipo['id'],
            'fecha_prestamo': equipo['fecha_prestamo'],
            'equipo': equipo['equipo'],
            'usuario': equipo['usuario'],
            'dias_prestado': dias_prestado
        })
    
    return render_template('alertas.html', equipos_no_devueltos=equipos_con_dias)

@app.route("/reportes")
def reportes():
    conn = get_db_connection()
    # Reporte de uso por usuario
    reporte_uso = conn.execute(
        '''
        SELECT u.nombre, u.cargo, COUNT(p.id) as total_prestamos
        FROM usuarios u
        LEFT JOIN prestamos p ON u.id = p.id_usuario
        GROUP BY u.id, u.nombre, u.cargo
        ORDER BY total_prestamos DESC
        '''
    ).fetchall()
    
    # Equipos más prestados
    equipos_populares = conn.execute(
        '''
        SELECT e.nombre, COUNT(p.id) as veces_prestado
        FROM equipos e
        LEFT JOIN prestamos p ON e.id = p.id_equipo
        GROUP BY e.id, e.nombre
        ORDER BY veces_prestado DESC
        '''
    ).fetchall()
    conn.close()
    return render_template('reportes.html', reporte_uso=reporte_uso, equipos_populares=equipos_populares)

if __name__ == '__main__':
    app.run(debug=True)