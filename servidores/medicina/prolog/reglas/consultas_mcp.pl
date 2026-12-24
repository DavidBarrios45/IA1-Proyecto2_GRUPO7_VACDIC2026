:- encoding(utf8).
% =============================================================================
%  Consultas de apoyo para las tools, resources y prompts del servidor MCP.
%
%  Este archivo NO agrega lógica clínica nueva: solo EXPONE en JSON lo que las
%  reglas de diagnostico.pl, contradicciones.pl y tratamiento.pl ya razonan, y
%  los hechos del conocimiento (enfermedades.pl, medicamentos.pl). Así las tools
%  de Python (src/servidor.py) consultan el motor sin reimplementar nada: toda
%  la decisión sigue viviendo en Prolog.
%
%  Predicados públicos (todos entran/salen por JSON para janus):
%    - enfermedades_json(-Json)                          resource enfermedades
%    - signos_alarma_json(-Json)                         resource signos-alarma
%    - medicamentos_por_principio_json(+Principio,-Json) resource medicamentos/{..}
%    - verificar_medicamentos_json(+JsonEntrada,-JsonSalida)  tool verificar_interacciones
%    - sugerir_alternativa_json(+JsonEntrada,-JsonSalida)     tool sugerir_alternativa
%    - termino_inventario_json(+Entrada,-Json)               tool revisar_existencias
%
%  Reutilizan ayudantes de farmacia.pl (valor_dict, a_atomo, a_texto, a_embarazo,
%  lista_atomos, asertar_*, dosis_de, nombre_*, diagnostico_resultado) y reglas de
%  tratamiento.pl (motivo_descarte_farmacologico, medicamento_seguro_para_caso,
%  familias_mismo_proposito, lista_unica_tratamiento).
% =============================================================================

% -----------------------------------------------------------------------------
%  Resolución del medicamento pedido: acepta el id del catálogo (ibuprofeno_400)
%  o el principio activo (ibuprofeno). Falla si no existe en el catálogo.
% -----------------------------------------------------------------------------
resolver_medicamento(Entrada, MedId) :-
    a_atomo(Entrada, Atomo),
    ( medicamento(Atomo, _, _, _) ->
        MedId = Atomo                       % vino el id del catálogo
    ; medicamento(MedId, _, Atomo, _)       % vino el principio activo
    ),
    !.

% -----------------------------------------------------------------------------
%  Término de inventario para la tool revisar_existencias.
%  La Base de datos (:8004) nombra el inventario por el PRINCIPIO ACTIVO, no por
%  el id del catálogo. Esta consulta traduce lo que la tool recibe —el id
%  (p. ej. paracetamol_500) o el principio activo— al principio activo, de modo
%  que revisar_existencias acepte los ids que devuelven recomendar_medicamento y
%  sugerir_alternativa. Si no es un id/principio conocido, encontrado=false y la
%  tool busca el texto original tal cual.
% -----------------------------------------------------------------------------
termino_inventario_json(Entrada, Json) :-
    ( resolver_medicamento(Entrada, MedId),
      medicamento(MedId, Nombre, Principio, _)
    ->  dict_create(R, t, [encontrado-true, medicamento-MedId,
                           nombre-Nombre, principio-Principio])
    ;   dict_create(R, t, [encontrado-false, consulta-Entrada])
    ),
    atom_json_dict(Json, R, []).

% =============================================================================
%  RESOURCES (hechos del conocimiento, sin paciente)
% =============================================================================

% medicina://enfermedades
enfermedades_json(Json) :-
    findall(D, enfermedad_dict(D), Lista),
    dict_create(R, enfermedades, [enfermedades-Lista]),
    atom_json_dict(Json, R, []).

enfermedad_dict(D) :-
    enfermedad(Id, Nombre),
    findall(S, sintoma_cardinal(Id, S), Cardinales),
    dict_create(D, e, [id-Id, nombre-Nombre, sintomas_cardinales-Cardinales]).

% medicina://signos-alarma
signos_alarma_json(Json) :-
    findall(D,
        ( sintoma_alarma(Ev), a_texto(Ev, Texto),
          dict_create(D, a, [id-Ev, nombre-Texto]) ),
        Lista),
    dict_create(R, s, [signos_alarma-Lista]),
    atom_json_dict(Json, R, []).

% medicina://medicamentos/{principio_activo}
medicamentos_por_principio_json(PrincipioCrudo, Json) :-
    a_atomo(PrincipioCrudo, Principio),
    findall(D, medicamento_principio_dict(Principio, D), Lista),
    dict_create(R, m, [principio_activo-Principio, medicamentos-Lista]),
    atom_json_dict(Json, R, []).

medicamento_principio_dict(Principio, D) :-
    medicamento(MedId, Nombre, Principio, Familia),
    a_texto(Familia, FamiliaTexto),
    dosis_de(MedId, Dosis),
    ( edad_minima(MedId, EdadMin) -> true ; EdadMin = 0 ),
    findall(E, indicacion(MedId, E), Indicaciones),
    findall(C, contraindicacion(MedId, C), Contraindicaciones),
    findall(I, interaccion(MedId, I), Interacciones),
    dict_create(D, med, [
        id-MedId, nombre-Nombre, principio-Principio,
        familia-Familia, familia_texto-FamiliaTexto,
        dosis-Dosis, edad_minima-EdadMin,
        indicaciones-Indicaciones,
        contraindicaciones-Contraindicaciones,
        interacciones-Interacciones
    ]).

% =============================================================================
%  PERFIL DEL PACIENTE PARA LAS TOOLS DE SEGURIDAD
%  Como cargar_consulta/1, pero NO expande las candidatas a "todas" cuando no se
%  dan: para verificar un medicamento solo pesan las condiciones explícitas del
%  paciente (alergias, crónicas, embarazo, edad, tratamiento actual) y, si acaso,
%  las candidatas que el usuario sí indicó.
% =============================================================================
cargar_perfil(Consulta) :-
    valor_dict(edad, Consulta, 30, EdadCruda), a_atomo(EdadCruda, Edad),
    valor_dict(peso, Consulta, 0, PesoCrudo), a_atomo(PesoCrudo, Peso),
    valor_dict(sexo, Consulta, desconocido, SexoCrudo), a_atomo(SexoCrudo, Sexo),
    valor_dict(embarazo, Consulta, no, EmbarazoCrudo), a_embarazo(EmbarazoCrudo, Embarazo),
    assertz(user:caso(consulta, 'Perfil', 'Verificacion de seguridad', basico)),
    assertz(user:paciente(consulta, 'Paciente', Edad, Peso, Sexo, Embarazo)),
    valor_dict(candidatas, Consulta, [], CandCrudas), lista_atomos(CandCrudas, Candidatas),
    forall(member(Enf, Candidatas), assertz(user:candidata(consulta, Enf))),
    valor_dict(presentes, Consulta, [], PresCrudas), lista_atomos(PresCrudas, Presentes),
    asertar_evidencias(Presentes, presente),
    valor_dict(ausentes, Consulta, [], AusCrudas), lista_atomos(AusCrudas, Ausentes),
    asertar_evidencias(Ausentes, ausente),
    valor_dict(alergias, Consulta, [], AlCrudas), lista_atomos(AlCrudas, Alergias),
    asertar_hechos_unarios(alergia, Alergias),
    valor_dict(cronicas, Consulta, [], CrCrudas), lista_atomos(CrCrudas, Cronicas),
    asertar_hechos_unarios(enfermedad_cronica, Cronicas),
    valor_dict(tratamiento_actual, Consulta, [], TrCrudas), lista_atomos(TrCrudas, Tratamiento),
    asertar_hechos_unarios(tratamiento_actual, Tratamiento),
    asertar_dias_evolucion(Consulta).

% =============================================================================
%  TOOL verificar_interacciones
%  Para cada medicamento pedido, reúne TODOS los motivos de descarte que las
%  reglas r15..r19 encuentran (alergia, contraindicación, edad, embarazo e
%  interacción). seguro=true si no hay ninguno.
%
%  Los medicamentos de la propia lista cuentan ADEMÁS como tratamiento
%  concomitante entre sí: así r19 detecta interacciones ENTRE los medicamentos
%  pedidos (p. ej. ibuprofeno con warfarina), no solo contra el tratamiento_actual
%  que ya tomaba el paciente.
% =============================================================================
verificar_medicamentos_json(JsonEntrada, JsonSalida) :-
    atom_json_dict(JsonEntrada, Consulta, []),
    snapshot((
        cargar_perfil(Consulta),
        valor_dict(medicamentos, Consulta, [], MedsCrudas),
        lista_atomos(MedsCrudas, Medicamentos),
        asertar_interacciones_lista(Medicamentos),
        findall(D, ( member(M, Medicamentos), verificacion_dict(M, D) ), Lista),
        dict_create(Resultado, verificacion, [medicamentos-Lista])
    )),
    atom_json_dict(JsonSalida, Resultado, []).

% Añade el principio activo de cada medicamento de la lista como tratamiento_actual,
% para que r19 (motivo_descarte_farmacologico/interaccion) cruce los medicamentos
% pedidos entre sí. Evita duplicar un principio que ya estaba (tratamiento previo del
% paciente u otra entrada de la lista), que generaría hallazgos repetidos. Para una
% entrada que no es del catálogo (p. ej. warfarina, un anticoagulante que la farmacia
% no dispensa) usa el átomo tal cual, porque igual es un principio válido en interaccion/2.
asertar_interacciones_lista(Medicamentos) :-
    forall( ( member(M, Medicamentos),
              principio_para_interaccion(M, Principio),
              \+ tratamiento_actual(consulta, Principio) ),
            assertz(user:tratamiento_actual(consulta, Principio)) ).

principio_para_interaccion(Entrada, Principio) :-
    ( resolver_medicamento(Entrada, MedId)
    ->  medicamento(MedId, _, Principio, _)
    ;   a_atomo(Entrada, Principio) ).

verificacion_dict(Entrada, D) :-
    resolver_medicamento(Entrada, MedId),
    !,
    medicamento(MedId, Nombre, Principio, _),
    findall(H, hallazgo_dict(MedId, H), Hallazgos),
    ( Hallazgos == [] -> Seguro = true ; Seguro = false ),
    dict_create(D, m, [
        consulta-Entrada, encontrado-true, medicamento-MedId,
        nombre-Nombre, principio-Principio, seguro-Seguro, hallazgos-Hallazgos
    ]).
verificacion_dict(Entrada, D) :-
    dict_create(D, m, [consulta-Entrada, encontrado-false, seguro-false, hallazgos-[]]).

hallazgo_dict(MedId, H) :-
    motivo_descarte_farmacologico(consulta, MedId, Motivo, Detalle),
    a_texto(Motivo, MotivoTexto),
    a_texto(Detalle, DetalleTexto),
    dict_create(H, h, [
        motivo-Motivo, motivo_texto-MotivoTexto,
        detalle-Detalle, detalle_texto-DetalleTexto
    ]).

% =============================================================================
%  TOOL sugerir_alternativa
%  Dado un medicamento y el cuadro del paciente, propone alternativas SEGURAS
%  (sin motivo de descarte) indicadas para el diagnóstico, con distinto principio
%  activo. Prioriza las del mismo propósito terapéutico y luego cualquier otra.
% =============================================================================
sugerir_alternativa_json(JsonEntrada, JsonSalida) :-
    atom_json_dict(JsonEntrada, Consulta, []),
    snapshot((
        cargar_consulta(Consulta),
        valor_dict(medicamento, Consulta, '', MedCrudo),
        sugerencia_dict(MedCrudo, Resultado)
    )),
    atom_json_dict(JsonSalida, Resultado, []).

sugerencia_dict(MedCrudo, Resultado) :-
    resolver_medicamento(MedCrudo, MedId),
    !,
    ( diagnostico_resultado(Dx, DxNombre, _, _) -> true ; Dx = null, DxNombre = null ),
    findall(A, alternativa_mismo_proposito(consulta, MedId, A), MismoProposito),
    findall(A, alternativa_otra_clase(consulta, MedId, A), OtraClase),
    append(MismoProposito, OtraClase, Todas0),
    lista_unica_tratamiento(Todas0, Todas),
    findall(D, ( member(Alt, Todas), alternativa_a_dict(Alt, D) ), Alternativas),
    ( Alternativas == [] -> Encontrado = false ; Encontrado = true ),
    dict_create(Resultado, s, [
        medicamento-MedId, encontrado-Encontrado,
        diagnostico-Dx, diagnostico_nombre-DxNombre,
        alternativas-Alternativas
    ]).
sugerencia_dict(MedCrudo, Resultado) :-
    dict_create(Resultado, s, [medicamento-MedCrudo, encontrado-false, alternativas-[]]).

alternativa_mismo_proposito(CasoId, MedDesc, Alt) :-
    medicamento(MedDesc, _, PrincipioDesc, FamiliaDesc),
    medicamento_seguro_para_caso(CasoId, Alt),
    medicamento(Alt, _, PrincipioAlt, FamiliaAlt),
    PrincipioAlt \= PrincipioDesc,
    familias_mismo_proposito(FamiliaDesc, FamiliaAlt).

alternativa_otra_clase(CasoId, MedDesc, Alt) :-
    medicamento(MedDesc, _, PrincipioDesc, _),
    medicamento_seguro_para_caso(CasoId, Alt),
    medicamento(Alt, _, PrincipioAlt, _),
    PrincipioAlt \= PrincipioDesc.

alternativa_a_dict(Alt, D) :-
    nombre_medicamento(Alt, Nombre),
    dosis_de(Alt, Dosis),
    medicamento(Alt, _, Principio, _),
    dict_create(D, a, [medicamento-Alt, nombre-Nombre, principio-Principio, dosis-Dosis]).
