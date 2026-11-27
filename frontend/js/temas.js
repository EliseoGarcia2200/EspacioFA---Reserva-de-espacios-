/**
 * temas.js — Sistema de persistencia y control de temas visuales
 * Proyecto: EspacioFA - Facultad de Administración
 */

document.addEventListener('DOMContentLoaded', () => {
    inicializarTemas();
});

function inicializarTemas() {
    const selectorTema = document.getElementById('theme-select');
    
    // 1. Intentar recuperar el tema guardado en el navegador. 
    // Si no existe, usamos 'theme-dark' como predeterminado (el que tienes por defecto).
    const temaGuardado = localStorage.getItem('tema-preferido') || 'theme-dark';
    
    // 2. Aplicar el tema al elemento <body> de inmediato al cargar la página
    document.body.className = temaGuardado;
    
    // 3. Si en la página actual existe el menú desplegable (<select>), sincronizar su valor
    if (selectorTema) {
        selectorTema.value = temaGuardado;
        
        // 4. Escuchar cuando el usuario seleccione una opción diferente
        selectorTema.addEventListener('change', (e) => {
            const nuevoTema = e.target.value;
            
            // Cambiar la clase del body para actualizar los colores al instante
            document.body.className = nuevoTema;
            
            // Guardar la elección en la memoria local del navegador
            localStorage.setItem('tema-preferido', nuevoTema);
        });
    }
}