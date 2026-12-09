-- AdoPetMyao · 2026-12-09
-- 1) Aprobar una solicitud cierra la adopción: la mascota pasa a "Adoptada"
--    (aparece en "Seguimiento de mis mascotas" del adoptante) y las demás
--    solicitudes pendientes de esa mascota se rechazan con aviso.
-- 2) La cita de entrega puede programarse después de aprobar.
-- 3) El chat admite fotos tomadas al momento y que el refugio pida una foto.
-- Ejecútalo completo en Supabase → SQL Editor. Es seguro ejecutarlo más de una vez.
begin;

-- En algunas bases estas funciones se crearon con otro tipo de retorno;
-- "create or replace" no puede cambiarlo, así que se eliminan y se vuelven a crear.
drop function if exists public.maow_cambiar(bigint,bigint,text,text);
drop function if exists public.maow_cita(bigint,bigint,date,time,text);
drop function if exists public.adopet_chat_v3(bigint,bigint,text,text,text);

create or replace function public.maow_cambiar(actor bigint, solicitud bigint, nuevo text, motivo text)
returns void language plpgsql set search_path = public, pg_temp as $$
declare
    animal mascotas%rowtype;
    ficha solicitudes%rowtype;
    otra record;
    destino bigint;
    tipo_aviso text;
    aviso text;
begin
    select m.* into animal from mascotas m join solicitudes s using (id_mascota)
    where s.id_solicitud = solicitud for update of m;
    select * into ficha from solicitudes where id_solicitud = solicitud for update;
    if not found or animal.estado_adopcion = 'Adoptada' then
        raise exception 'Solicitud inexistente o adopción cerrada.';
    end if;
    if nuevo = 'Cancelada' and actor = ficha.id_adoptante
       and ficha.estado_solicitud = 'Pendiente' then
        destino := animal.id_publicador;
        tipo_aviso := 'solicitud_cancelada';
        aviso := 'Solicitud para ' || animal.nombre || ' — Cancelada.';
    elsif nuevo in ('Aprobada','Rechazada') and actor = animal.id_publicador
          and ficha.estado_solicitud = 'Pendiente' then
        if nuevo = 'Rechazada' and nullif(trim(motivo),'') is null then
            raise exception 'Escribe el motivo del rechazo.';
        end if;
        destino := ficha.id_adoptante;
        if nuevo = 'Aprobada' then
            tipo_aviso := 'solicitud_aprobada';
            aviso := '¡Felicidades! Tu solicitud para ' || animal.nombre || ' fue aprobada. Ya es parte de tu familia.';
        else
            tipo_aviso := 'solicitud_rechazada';
            aviso := 'Solicitud para ' || animal.nombre || ' — Rechazada.';
        end if;
    else
        raise exception 'La solicitud ya cambió de estado o no tienes permiso.';
    end if;

    update solicitudes set estado_solicitud = nuevo,
        motivo_rechazo = case when nuevo = 'Rechazada' then trim(motivo) end
    where id_solicitud = solicitud;

    if nuevo = 'Aprobada' then
        -- La adopción queda cerrada a favor de esta familia.
        update mascotas set estado_adopcion = 'Adoptada' where id_mascota = animal.id_mascota;
        for otra in select id_solicitud, id_adoptante from solicitudes
                    where id_mascota = animal.id_mascota and id_solicitud <> solicitud
                      and estado_solicitud = 'Pendiente' loop
            update solicitudes set estado_solicitud = 'Rechazada',
                motivo_rechazo = animal.nombre || ' ya fue adoptada por otra familia.'
            where id_solicitud = otra.id_solicitud;
            insert into notificaciones (id_usuario,id_solicitud,tipo,mensaje)
            values (otra.id_adoptante, otra.id_solicitud, 'solicitud_rechazada',
                    'Solicitud para ' || animal.nombre || ' — ya fue adoptada por otra familia.');
        end loop;
    elsif nuevo = 'Cancelada' and animal.estado_adopcion = 'En Proceso'
       and not exists (select 1 from solicitudes where id_mascota = animal.id_mascota
                       and estado_solicitud in ('Pendiente','Aprobada')) then
        update mascotas set estado_adopcion = 'Disponible' where id_mascota = animal.id_mascota;
    end if;

    insert into notificaciones (id_usuario,id_solicitud,tipo,mensaje)
    values (destino, solicitud, tipo_aviso, aviso);
end $$;

-- La cita (entrega o visita) ya no exige que la adopción siga abierta.
create or replace function public.maow_cita(actor bigint, solicitud bigint, fecha date, hora time, sitio text)
returns void language plpgsql set search_path = public, pg_temp as $$
declare
    adoptante bigint;
    nombre_animal text;
begin
    select s.id_adoptante, m.nombre into adoptante, nombre_animal
    from mascotas m join solicitudes s using (id_mascota)
    where s.id_solicitud = solicitud and m.id_publicador = actor and s.estado_solicitud = 'Aprobada'
    for update of m,s;
    if not found then raise exception 'La cita requiere una solicitud aprobada de tu publicación.'; end if;
    if fecha + hora <= (now() at time zone 'America/Mexico_City') or nullif(trim(sitio),'') is null then
        raise exception 'Indica un lugar y una fecha y hora futuras.';
    end if;
    if exists (select 1 from citas where id_solicitud = solicitud and fecha_cita = fecha and hora_cita = hora) then
        raise exception 'Ya existe una cita para esa fecha y hora.';
    end if;
    insert into citas (id_solicitud,fecha_cita,hora_cita,lugar) values (solicitud,fecha,hora,trim(sitio));
    insert into notificaciones (id_usuario,id_solicitud,tipo,mensaje) values
    (adoptante,solicitud,'cita_programada','Cita para ' || nombre_animal || ' el ' ||
     to_char(fecha,'DD/MM/YYYY') || ' a las ' || to_char(hora,'HH24:MI') || ' en ' || trim(sitio) || '.');
end $$;

-- Mensajes con foto y peticiones de foto.
alter table public.mensajes add column if not exists foto text;
alter table public.mensajes add column if not exists tipo varchar not null default 'texto';

create or replace function public.adopet_chat_v3(actor bigint, solicitud bigint, texto text,
                                                 foto text default null, tipo text default 'texto')
returns jsonb language plpgsql set search_path = public, pg_temp as $$
declare
    nombre_animal text;
    publicador bigint;
    adoptante bigint;
    destino bigint;
begin
    select m.nombre, m.id_publicador, s.id_adoptante into nombre_animal, publicador, adoptante
    from mascotas m join solicitudes s using (id_mascota)
    where s.id_solicitud = solicitud and actor in (m.id_publicador,s.id_adoptante)
      and s.estado_solicitud in ('Pendiente','Aprobada')
    for update of m,s;
    if not found then raise exception 'La conversación está cerrada o no tienes acceso.'; end if;
    destino := case when actor = publicador then adoptante else publicador end;

    if tipo = 'pide_foto' then
        if actor <> publicador then raise exception 'Solo el refugio puede pedir fotos.'; end if;
        insert into mensajes (id_solicitud,id_remitente,contenido,tipo)
        values (solicitud, actor, coalesce(nullif(trim(texto),''),
                '¿Nos compartes una foto de hoy de ' || nombre_animal || '? Tómala en este momento desde el chat.'), 'pide_foto');
        insert into notificaciones (id_usuario,id_solicitud,tipo,mensaje)
        values (destino, solicitud, 'foto_solicitada', 'El refugio pidió una foto de hoy de ' || nombre_animal || '.');
        return '[]'::jsonb;
    elsif tipo = 'foto' then
        if foto is null or foto !~ '^[a-f0-9]{48}\.jpg$' then raise exception 'La foto no es válida.'; end if;
        if length(coalesce(texto,'')) > 1000 then raise exception 'El comentario de la foto es demasiado largo.'; end if;
        insert into mensajes (id_solicitud,id_remitente,contenido,foto,tipo)
        values (solicitud, actor, coalesce(nullif(trim(texto),''), 'Foto tomada en este momento'), foto, 'foto');
        return '[]'::jsonb;
    elsif texto is not null then
        if length(trim(texto)) not between 1 and 4000 then raise exception 'Mensaje vacío o demasiado largo.'; end if;
        insert into mensajes (id_solicitud,id_remitente,contenido,tipo) values (solicitud,actor,trim(texto),'texto');
        return '[]'::jsonb;
    end if;

    -- Las columnas "tipo" y "foto" se llaman igual que los parámetros: se califican con "x".
    update mensajes x set leido = true where x.id_solicitud = solicitud and x.id_remitente <> actor and not x.leido;
    return (select coalesce(jsonb_agg(jsonb_build_object(
                'id', x.id_mensaje, 'propio', x.id_remitente = actor, 'contenido', x.contenido,
                'fecha_envio', x.fecha_envio, 'leido', x.leido, 'tipo', x.tipo, 'foto', x.foto is not null)
            order by x.fecha_envio, x.id_mensaje), '[]'::jsonb)
            from mensajes x where x.id_solicitud = solicitud);
end $$;

revoke all on function public.maow_cambiar(bigint,bigint,text,text), public.maow_cita(bigint,bigint,date,time,text),
    public.adopet_chat_v3(bigint,bigint,text,text,text) from public, anon, authenticated;
grant execute on function public.maow_cambiar(bigint,bigint,text,text), public.maow_cita(bigint,bigint,date,time,text),
    public.adopet_chat_v3(bigint,bigint,text,text,text) to service_role;

-- Corrige adopciones aprobadas antes de este cambio que quedaron "En Proceso".
update public.mascotas m set estado_adopcion = 'Adoptada'
where m.estado_adopcion = 'En Proceso'
  and exists (select 1 from public.solicitudes s
              where s.id_mascota = m.id_mascota and s.estado_solicitud = 'Aprobada');

notify pgrst, 'reload schema';
commit;
