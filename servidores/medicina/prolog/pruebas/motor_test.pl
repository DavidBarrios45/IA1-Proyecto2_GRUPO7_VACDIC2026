:- encoding(utf8).
% =============================================================================
%  Pruebas plunit del motor de consulta en vivo 
%
%  Cada prueba arma una CONSULTA como la que enviaria la tool MCP, llama al
%  motor (evaluar_consulta/2) y verifica el resultado. No hay pacientes quemados.
%
%  Ejecutar:  swipl -g run_tests -t halt pruebas/motor_test.pl
% =============================================================================

:- use_module(library(plunit)).   % framework de pruebas de SWI-Prolog

% Carga el motor (farmacia.pl) de forma relativa a esta carpeta de pruebas.
:- prolog_load_context(directory, Dir),
   atomic_list_concat([Dir, '/../farmacia.pl'], RutaMotor),
   consult(RutaMotor).

% -----------------------------------------------------------------------------
%  Ayudantes de las pruebas (leen el resultado del motor).
% -----------------------------------------------------------------------------

% ids_tratamiento(+Resultado, -Ids): lista de ids de medicamentos recomendados.
ids_tratamiento(Resultado, Ids) :-
    get_dict(tratamiento, Resultado, Lista),
    findall(Id, (member(Med, Lista), get_dict(medicamento, Med, Id)), Ids).

% descartado_por(+Resultado, +MedId, +Motivo): un medicamento fue descartado por ese motivo.
descartado_por(Resultado, MedId, Motivo) :-
    get_dict(descartados, Resultado, Lista),
    member(Desc, Lista),
    get_dict(medicamento, Desc, MedId),
    get_dict(motivo, Desc, Motivo).

% hay_alarma(+Resultado, +EvidenciaId): un signo de alarma aparece en el resultado.
hay_alarma(Resultado, EvidenciaId) :-
    get_dict(alarmas, Resultado, Lista),
    member(Alarma, Lista),
    get_dict(evidencia, Alarma, EvidenciaId).

% consulta_fiebre(-Consulta): caso febril (influenza con dengue no descartable).
consulta_fiebre(_{
    edad: 15, peso: 56, sexo: m, embarazo: no,
    alergias: [penicilinas],
    cronicas: [rinitis_alergica],
    tratamiento_actual: [cetirizina],
    candidatas: [dengue, influenza, covid19, faringitis_bacteriana],
    presentes: [fiebre, escalofrios, mialgias, cefalea, fatiga, tos,
                rinorrea_acuosa, odinofagia, prueba_influenza_positiva,
                prueba_covid_negativa, prueba_estreptococo_negativa],
    ausentes: [dolor_retroocular, exantema, exudado_amigdalino, anosmia_ageusia],
    dias_evolucion: 3
}).

:- begin_tests(motor).

% --- Diagnostico correcto ----------------------------------------------------
test(diagnostico_mas_probable_es_influenza) :-
    consulta_fiebre(C),
    evaluar_consulta(C, R),
    get_dict(diagnostico, R, Dx),
    get_dict(nivel, R, Nivel),
    assertion(Dx == influenza),
    assertion(Nivel == alta).

% --- Seguridad: los AINE se descartan por el dengue no descartable -----------
test(ibuprofeno_descartado_por_contraindicacion_con_dengue) :-
    consulta_fiebre(C),
    evaluar_consulta(C, R),
    assertion(descartado_por(R, ibuprofeno_400, contraindicacion)),
    ids_tratamiento(R, Ids),
    assertion(\+ member(ibuprofeno_400, Ids)).   % nunca se recomienda

% --- El tratamiento seguro contiene paracetamol y oseltamivir ----------------
test(tratamiento_seguro_de_influenza) :-
    consulta_fiebre(C),
    evaluar_consulta(C, R),
    ids_tratamiento(R, Ids),
    assertion(member(paracetamol_500, Ids)),
    assertion(member(oseltamivir_75, Ids)).

% --- Sin signos de alarma no se refiere al medico ----------------------------
test(sin_referencia_cuando_no_hay_alarma) :-
    consulta_fiebre(C),
    evaluar_consulta(C, R),
    get_dict(requiere_referencia, R, Ref),
    assertion(Ref == false).

% --- Un signo de alarma obliga a referir al medico ---------------------------
test(alarma_obliga_referencia) :-
    C = _{ edad: 30, candidatas: [amebiasis, gastroenteritis_viral],
           presentes: [diarrea_con_moco, dolor_abdominal, tenesmo_rectal, sangre_en_heces],
           dias_evolucion: 10 },
    evaluar_consulta(C, R),
    assertion(hay_alarma(R, sangre_en_heces)),
    get_dict(requiere_referencia, R, Ref),
    assertion(Ref == true).

% --- Embarazo descarta el metronidazol ---------------------------------------
test(embarazo_descarta_metronidazol) :-
    C = _{ edad: 28, embarazo: si, candidatas: [amebiasis],
           presentes: [diarrea_con_moco, dolor_abdominal, tenesmo_rectal, prueba_copro_ameba],
           dias_evolucion: 14 },
    evaluar_consulta(C, R),
    assertion(descartado_por(R, metronidazol_500, embarazo)),
    ids_tratamiento(R, Ids),
    assertion(\+ member(metronidazol_500, Ids)).

% --- Alergia a penicilina descarta la amoxicilina ----------------------------
test(alergia_penicilina_descarta_amoxicilina) :-
    C = _{ edad: 20, alergias: [penicilinas], candidatas: [faringitis_bacteriana],
           presentes: [odinofagia, fiebre, exudado_amigdalino, adenopatia_cervical,
                       prueba_estreptococo_positiva],
           dias_evolucion: 3 },
    evaluar_consulta(C, R),
    assertion(descartado_por(R, amoxicilina_500, alergia)),
    ids_tratamiento(R, Ids),
    assertion(\+ member(amoxicilina_500, Ids)).

% --- Datos insuficientes: sin diagnostico y con referencia -------------------
test(datos_insuficientes_no_diagnostican) :-
    C = _{ edad: 30, presentes: [] },
    evaluar_consulta(C, R),
    get_dict(diagnostico, R, Dx),
    get_dict(requiere_referencia, R, Ref),
    assertion(Dx == null),
    assertion(Ref == true).

% --- Interaccion ENTRE los medicamentos de la propia lista -------------------
% La tool verificar_interacciones debe cruzar los medicamentos pedidos entre si,
% no solo contra el tratamiento_actual: ibuprofeno + warfarina en la misma lista
% deben marcar al ibuprofeno como no seguro por interaccion con warfarina.
test(interaccion_entre_medicamentos_de_la_lista) :-
    verificar_medicamentos_json(
        '{"medicamentos":["ibuprofeno_400","warfarina"]}', Json),
    atom_json_dict(Json, R, [value_string_as(atom)]),
    get_dict(medicamentos, R, Meds),
    once(( member(Ibu, Meds), get_dict(medicamento, Ibu, ibuprofeno_400) )),
    assertion(get_dict(seguro, Ibu, false)),
    get_dict(hallazgos, Ibu, Hallazgos),
    assertion(( member(H, Hallazgos),
                get_dict(motivo, H, interaccion),
                get_dict(detalle, H, warfarina) )).

% --- Sin otro medicamento concomitante, el ibuprofeno solo es seguro ---------
% Control: la deteccion entre lista no debe inventar interacciones espurias.
test(medicamento_solo_sin_interaccion_es_seguro) :-
    verificar_medicamentos_json('{"medicamentos":["ibuprofeno_400"]}', Json),
    atom_json_dict(Json, R, []),
    get_dict(medicamentos, R, [Ibu]),
    assertion(get_dict(seguro, Ibu, true)).

% --- Aislamiento: una consulta no contamina a la siguiente (snapshot) --------
test(consultas_consecutivas_estan_aisladas) :-
    consulta_fiebre(C1),
    evaluar_consulta(C1, R1),
    get_dict(diagnostico, R1, Dx1),
    assertion(Dx1 == influenza),
    C2 = _{ edad: 30, presentes: [] },   % consulta vacia inmediatamente despues
    evaluar_consulta(C2, R2),
    get_dict(diagnostico, R2, Dx2),
    assertion(Dx2 == null).              % no hereda nada de la consulta anterior

:- end_tests(motor).
