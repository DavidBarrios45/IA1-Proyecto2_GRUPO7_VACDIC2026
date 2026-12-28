:- encoding(utf8).
% =============================================================================
%  Punto de carga unico y motor de consulta en vivo 
%
%  QUE HACE ESTE ARCHIVO:
%    1. Declara los predicados dinamicos del paciente (los datos llegan en vivo).
%    2. Carga el conocimiento de dominio (enfermedades y medicamentos).
%    3. Carga toda la logica de inferencia (reglas/*.pl): diagnostico,
%       contradicciones, tratamiento y explicacion. (Criterio T2.1: la logica
%       de diagnostico, contraindicaciones y signos de alarma vive en Prolog.)
%    4. Expone un MOTOR DE CONSULTA que recibe los datos del paciente en el acto,
%       razona y limpia todo despues (snapshot). Asi NO hay datos quemados.
%
%  La farmacia NO guarda pacientes: cada consulta llega desde la tool MCP
%    con sus propios datos, se evalua y se descarta. 
%
%  COMO LO CONSULTA PYTHON (janus): servidores/medicina/src/motor.py
%    janus carga este archivo y llama a evaluar_consulta_json/2 con un JSON.
% =============================================================================

% -----------------------------------------------------------------------------
%  Librerias usadas por el motor.
% -----------------------------------------------------------------------------
:- use_module(library(http/json)).    % atom_json_dict/3: puente JSON <-> dict
:- use_module(library(lists)).        % member/2, etc.

% -----------------------------------------------------------------------------
%  1. DECLARACIONES DE HECHOS DEL PACIENTE (dinamicos: se asertan en cada consulta)
% -----------------------------------------------------------------------------
:- dynamic
    caso/4,                 % caso(Id, Titulo, Descripcion, Nivel)
    paciente/6,             % paciente(Id, Nombre, Edad, Peso, Sexo, Embarazo)
    alergia/2,              % alergia(Id, PrincipioActivoOFamilia)
    enfermedad_cronica/2,   % enfermedad_cronica(Id, Condicion)
    tratamiento_actual/2,   % tratamiento_actual(Id, PrincipioActivoQueYaToma)
    candidata/2,            % candidata(Id, Enfermedad)
    evidencia/4,            % evidencia(Id, EvidenciaId, Tipo, presente|ausente)
    resultado_prueba/3,     % resultado_prueba(Id, PruebaId, TextoResultado)
    inicio_evidencia/3,     % inicio_evidencia(Id, EvidenciaId, DiaInicio)
    dias_evolucion/2,       % dias_evolucion(Id, Dias)
    antecedente/3,          % antecedente(Id, AntecedenteId, Tipo)
    declaracion/5.          % declaracion(Id, DeclId, Fuente, Sobre, si|no)

% -----------------------------------------------------------------------------
%  2 y 3. CARGA DE LA BASE DE CONOCIMIENTO Y DE LAS REGLAS
%     Se cargan en el modulo 'user' y de forma relativa a este archivo, para que
%     funcione sin importar desde que carpeta se lance swipl o janus.
% -----------------------------------------------------------------------------

% cargar_relativo(+DirBase, +RutaRelativa): carga un archivo .pl del proyecto.
cargar_relativo(DirBase, RutaRelativa) :-
    atomic_list_concat([DirBase, '/', RutaRelativa], RutaAbsoluta),
    load_files(user:RutaAbsoluta, [encoding(utf8)]).

% Directiva de carga: se ejecuta una sola vez al consultar farmacia.pl.
:- prolog_load_context(directory, Dir),
   cargar_relativo(Dir, 'conocimiento/enfermedades.pl'),   % 12 enfermedades + alarmas
   cargar_relativo(Dir, 'conocimiento/medicamentos.pl'),   % 26 medicamentos
   cargar_relativo(Dir, 'reglas/utilidades.pl'),           % listas y recursividad
   cargar_relativo(Dir, 'reglas/diagnostico.pl'),          % inferencia diagnostica
   cargar_relativo(Dir, 'reglas/contradicciones.pl'),      % alarmas y referencia
   cargar_relativo(Dir, 'reglas/tratamiento.pl'),          % seguridad farmacologica
   cargar_relativo(Dir, 'reglas/explicacion.pl'),          % reglas activadas (r01..r20)
   cargar_relativo(Dir, 'reglas/consultas_mcp.pl').        % consultas JSON para las tools MCP

% =============================================================================
%  4. MOTOR DE CONSULTA EN VIVO
% =============================================================================

% -----------------------------------------------------------------------------
%  4.1 Normalizacion del borde (janus/JSON manda textos; Prolog razona con atomos)
%      Da igual si un valor llega como string "fiebre" o como atomo fiebre:
%      estos ayudantes lo dejan siempre como atomo para que unifique con la base.
% -----------------------------------------------------------------------------

% a_atomo(+Valor, -Atomo): convierte string a atomo; deja intactos atomo y numero.
a_atomo(Valor, Valor) :- atom(Valor), !.
a_atomo(Valor, Atomo) :- string(Valor), !, atom_string(Atomo, Valor).
a_atomo(Valor, Valor) :- number(Valor), !.

% lista_atomos(+ListaCruda, -ListaAtomos): normaliza cada elemento de una lista.
lista_atomos([], []).
lista_atomos([Cabeza | Resto], [CabezaAtomo | RestoAtomos]) :-
    a_atomo(Cabeza, CabezaAtomo),
    lista_atomos(Resto, RestoAtomos).

% valor_dict(+Clave, +Dict, +PorDefecto, -Valor): lee una clave opcional del dict.
% Si la clave no existe, devuelve el valor por defecto (no falla).
valor_dict(Clave, Dict, _, Valor) :-
    get_dict(Clave, Dict, Valor), !.
valor_dict(_, _, PorDefecto, PorDefecto).

% a_embarazo(+Valor, -si|no): interpreta el indicador de embarazo que llega.
% Acepta true/false (JSON), si/no y textos; cualquier cosa "verdadera" => si.
a_embarazo(true, si) :- !.
a_embarazo(si, si) :- !.
a_embarazo("si", si) :- !.
a_embarazo(_, no).

% -----------------------------------------------------------------------------
%  4.2 Carga de la consulta en la base (asertando los hechos del paciente)
%      Se ejecuta SIEMPRE dentro de snapshot/1, por eso no hace falta limpiar a
%      mano: al cerrar el snapshot, todo lo asertado se revierte solo.
% -----------------------------------------------------------------------------
cargar_consulta(Consulta) :-
    % --- Ficha del paciente (edad y embarazo son los unicos datos clinicos
    %     que usan las reglas de seguridad; el resto es informativo) ---
    valor_dict(edad, Consulta, 30, EdadCruda),          % 30 = adulto por defecto
    a_atomo(EdadCruda, Edad),
    valor_dict(peso, Consulta, 0, PesoCrudo),
    a_atomo(PesoCrudo, Peso),
    valor_dict(sexo, Consulta, desconocido, SexoCrudo),
    a_atomo(SexoCrudo, Sexo),
    valor_dict(embarazo, Consulta, no, EmbarazoCrudo),
    a_embarazo(EmbarazoCrudo, Embarazo),
    assertz(user:caso(consulta, 'Consulta en vivo', 'Consulta recibida por MCP', basico)),
    assertz(user:paciente(consulta, 'Paciente', Edad, Peso, Sexo, Embarazo)),
    % --- Enfermedades candidatas: si no las dan, se evaluan TODAS las del catalogo ---
    valor_dict(candidatas, Consulta, [], CandidatasCrudas),
    lista_atomos(CandidatasCrudas, Candidatas),
    asertar_candidatas(Candidatas),
    % --- Evidencias presentes y ausentes ---
    valor_dict(presentes, Consulta, [], PresentesCrudas),
    lista_atomos(PresentesCrudas, Presentes),
    asertar_evidencias(Presentes, presente),
    valor_dict(ausentes, Consulta, [], AusentesCrudas),
    lista_atomos(AusentesCrudas, Ausentes),
    asertar_evidencias(Ausentes, ausente),
    % --- Alergias, enfermedades cronicas y tratamiento actual ---
    valor_dict(alergias, Consulta, [], AlergiasCrudas),
    lista_atomos(AlergiasCrudas, Alergias),
    asertar_hechos_unarios(alergia, Alergias),
    valor_dict(cronicas, Consulta, [], CronicasCrudas),
    lista_atomos(CronicasCrudas, Cronicas),
    asertar_hechos_unarios(enfermedad_cronica, Cronicas),
    valor_dict(tratamiento_actual, Consulta, [], TratamientoCrudo),
    lista_atomos(TratamientoCrudo, Tratamiento),
    asertar_hechos_unarios(tratamiento_actual, Tratamiento),
    % --- Dias de evolucion (opcional) ---
    asertar_dias_evolucion(Consulta).

% asertar_candidatas(+Lista): si la lista viene vacia, usa todas las enfermedades.
asertar_candidatas([]) :-
    !,
    forall(enfermedad(Enf, _), assertz(user:candidata(consulta, Enf))).
asertar_candidatas(Lista) :-
    forall(member(Enf, Lista), assertz(user:candidata(consulta, Enf))).

% asertar_evidencias(+Lista, +Estado): registra cada evidencia con su estado.
asertar_evidencias([], _).
asertar_evidencias([Ev | Resto], Estado) :-
    assertz(user:evidencia(consulta, Ev, sintoma, Estado)),
    asertar_evidencias(Resto, Estado).

% asertar_hechos_unarios(+Predicado, +Lista): asertar P(consulta, X) por cada X.
asertar_hechos_unarios(_, []).
asertar_hechos_unarios(Predicado, [X | Resto]) :-
    Hecho =.. [Predicado, consulta, X],
    assertz(user:Hecho),
    asertar_hechos_unarios(Predicado, Resto).

% asertar_dias_evolucion(+Consulta): solo asertar si viene el dato.
asertar_dias_evolucion(Consulta) :-
    get_dict(dias_evolucion, Consulta, DiasCrudo),
    a_atomo(DiasCrudo, Dias),
    number(Dias),
    !,
    assertz(user:dias_evolucion(consulta, Dias)).
asertar_dias_evolucion(_).

% -----------------------------------------------------------------------------
%  4.3 Construccion del resultado consultando las reglas de Prolog
%      Toda la inferencia la hacen los predicados de reglas/*.pl; aqui solo se
%      recolectan sus respuestas en un dict listo para devolver como JSON.
% -----------------------------------------------------------------------------
construir_resultado(Resultado) :-
    diagnostico_resultado(Diagnostico, NombreDx, Nivel, Puntaje),
    findall(ProbDict, probabilidad_dict(ProbDict), Probabilidades),
    tratamiento_dicts(Tratamiento),
    findall(DescDict, descartado_dict(DescDict), Descartados),
    findall(AlarmaDict, alarma_dict(AlarmaDict), Alarmas),
    ( requiere_referencia(consulta) -> Referencia = true ; Referencia = false ),
    findall(ReglaDict, regla_activada_dict(ReglaDict), Reglas),
    dict_create(Resultado, resultado, [
        diagnostico-Diagnostico,
        diagnostico_nombre-NombreDx,
        nivel-Nivel,
        puntaje-Puntaje,
        probabilidades-Probabilidades,
        tratamiento-Tratamiento,
        descartados-Descartados,
        alarmas-Alarmas,
        requiere_referencia-Referencia,
        reglas-Reglas
    ]).

% diagnostico_resultado(-Id, -Nombre, -Nivel, -Puntaje): diagnostico mas probable,
% o null si no hay uno unico (empate o sin datos suficientes).
diagnostico_resultado(Diagnostico, Nombre, Nivel, Puntaje) :-
    diagnostico_mas_probable(consulta, Enf),
    !,
    Diagnostico = Enf,
    nombre_enfermedad(Enf, Nombre),
    probabilidad(consulta, Enf, Nivel, Puntaje).
diagnostico_resultado(null, null, null, 0).

% probabilidad_dict(-Dict): una fila por candidata con su nivel y puntaje.
probabilidad_dict(Dict) :-
    probabilidad(consulta, Enf, Nivel, Puntaje),
    nombre_enfermedad(Enf, Nombre),
    dict_create(Dict, prob, [enfermedad-Enf, nombre-Nombre, nivel-Nivel, puntaje-Puntaje]).

% tratamiento_dicts(-Lista): medicamentos seguros recomendados, con dosis de referencia.
tratamiento_dicts(Lista) :-
    tratamiento_recomendado(consulta, MedIds),
    findall(Dict,
        ( member(MedId, MedIds),
          nombre_medicamento(MedId, Nombre),
          dosis_de(MedId, Dosis),
          dict_create(Dict, med, [medicamento-MedId, nombre-Nombre, dosis-Dosis])
        ),
        Lista).

% descartado_dict(-Dict): un medicamento descartado con su motivo y detalle.
descartado_dict(Dict) :-
    medicamento_descartado(consulta, MedId, Motivo, Detalle),
    nombre_medicamento(MedId, Nombre),
    a_texto(Detalle, DetalleTexto),
    dict_create(Dict, descarte,
        [medicamento-MedId, nombre-Nombre, motivo-Motivo, detalle-DetalleTexto]).

% alarma_dict(-Dict): un signo de alarma presente en la consulta.
alarma_dict(Dict) :-
    alarma(consulta, Ev),
    a_texto(Ev, Texto),
    dict_create(Dict, alarma, [evidencia-Ev, nombre-Texto]).

% regla_activada_dict(-Dict): cada regla r01..r20 que se activo, con su descripcion.
% Combina las reglas del diagnostico y las del tratamiento sin repetir.
regla_activada_dict(Dict) :-
    regla_activada_id(Id),
    regla(Id, Descripcion),
    dict_create(Dict, regla, [id-Id, descripcion-Descripcion]).

% regla_activada_id(-Id): identificadores unicos de reglas activadas en la consulta.
regla_activada_id(Id) :-
    findall(R, reglas_de_consulta(R), Todas),
    sort(Todas, Unicas),
    member(Id, Unicas).

% reglas_de_consulta(-Id): union de reglas del diagnostico y del tratamiento.
reglas_de_consulta(Id) :-
    diagnostico_mas_probable(consulta, Enf),
    explicacion(consulta, Enf, Reglas),
    member(Id, Reglas).
reglas_de_consulta(Id) :-
    explicacion(consulta, tratamiento, Reglas),
    member(Id, Reglas).

% --- Ayudantes de texto legible ---

% nombre_enfermedad(+Id, -Nombre): nombre legible de la enfermedad (o el id).
nombre_enfermedad(Id, Nombre) :- enfermedad(Id, Nombre), !.
nombre_enfermedad(Id, Id).

% nombre_medicamento(+Id, -Nombre): nombre comercial del medicamento (o el id).
nombre_medicamento(Id, Nombre) :- medicamento(Id, Nombre, _, _), !.
nombre_medicamento(Id, Id).

% dosis_de(+MedId, -Dosis): dosis de referencia del medicamento (o cadena vacia).
dosis_de(MedId, Dosis) :- dosis_referencia(MedId, Dosis), !.
dosis_de(_, '').

% a_texto(+Id, -Texto): traduce un atomo a su texto en espanol si existe texto/2.
a_texto(Id, Texto) :- texto(Id, Texto), !.
a_texto(Id, Id).

% -----------------------------------------------------------------------------
%  4.4 API publica del motor
% -----------------------------------------------------------------------------

% evaluar_consulta(+Consulta, -Resultado):
%   Consulta y Resultado son dicts de Prolog. Se usa en las pruebas plunit.
%   snapshot/1 ejecuta todo en una vista aislada de la base: los hechos del
%   paciente que se asertan dentro se revierten automaticamente al salir,
%   incluso si algo falla. Por eso dos consultas seguidas nunca se contaminan.
evaluar_consulta(Consulta, Resultado) :-
    snapshot((
        cargar_consulta(Consulta),
        construir_resultado(Resultado)
    )).

% evaluar_consulta_json(+JsonEntrada, -JsonSalida):
%   Version para janus/Python. Recibe un JSON (atomo o string), lo convierte a
%   dict, evalua y devuelve el resultado como JSON. Transportar JSON evita
%   cualquier ambiguedad de tipos entre Python y Prolog.
evaluar_consulta_json(JsonEntrada, JsonSalida) :-
    atom_json_dict(JsonEntrada, Consulta, []),
    evaluar_consulta(Consulta, Resultado),
    atom_json_dict(JsonSalida, Resultado, []).

% motor_listo/0: verificacion simple de que la base cargo (util para janus y humo).
motor_listo :-
    enfermedad(_, _),
    medicamento(_, _, _, _),
    !.
