from odoo import models, fields, api, exceptions
from datetime import timedelta

class GestorPropuesta(models.Model):
    _name = 'gestor.propuesta'
    _description = 'Propuesta de Evento'
    # QUITAMOS 'gestor.propuesta' de aquí:
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Título', required=True, tracking=True)
    alumno_id = fields.Many2one('res.users', string='Alumno', default=lambda self: self.env.user)
    
    # IMPORTANTE: required=False para que el método create pueda generarla solo
    survey_id = fields.Many2one('survey.survey', string='Encuesta de Asistencia', required=False)
    
    asistencia_minima = fields.Integer(string='Mínimo Requerido', default=10)
    votos_count = fields.Integer(string='Votos Recibidos', compute='_compute_votos')
    survey_url = fields.Char(string='Enlace para Votar', compute='_compute_survey_url')

    state = fields.Selection([
        ('borrador', 'Borrador'),
        ('votacion', 'En Votación'),
        ('revision_profesor', 'Revisión Profesor'),
        ('aprobado_profesor', 'Aprobado por Profesor'),
        ('aprobado', 'Aprobado Final (Admin)'),
        ('cancelado', 'Rechazado'),
    ], default='borrador', tracking=True)

    @api.depends('survey_id')
    def _compute_votos(self):
        for record in self:
            if record.survey_id:
                # CORRECCIÓN: Buscamos en el modelo de líneas de respuesta
                # Pero filtramos por el valor del campo 'value' de la respuesta sugerida vinculada
                votos_positivos = self.env['survey.user_input.line'].search_count([
                    ('survey_id', '=', record.survey_id.id),
                    ('answer_type', '=', 'suggestion'),
                    ('suggested_answer_id.value', '=', 'Sí, asistiré') # Buscamos por el texto de la opción
                ])
                record.votos_count = votos_positivos
            else:
                record.votos_count = 0

    @api.depends('survey_id')
    def _compute_survey_url(self):
        for record in self:
            if record.survey_id:
                record.survey_url = record.survey_id.get_start_url()
            else:
                record.survey_url = False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Creamos la encuesta automática
            survey = self.env['survey.survey'].create({
                'title': vals.get('name'),
                'access_mode': 'public',
                'users_can_signup': True,
            })
            # Creamos página y pregunta
            page = self.env['survey.question'].create({
                'title': 'Votación Rápida',
                'survey_id': survey.id,
                'is_page': True,
                'sequence': 1,
            })
            self.env['survey.question'].create({
                'survey_id': survey.id,
                'title': '¿Participarás en este evento?',
                'question_type': 'simple_choice',
                'sequence': 2,
                'suggested_answer_ids': [
                    (0, 0, {'value': 'Sí, asistiré'}),
                    (0, 0, {'value': 'No, gracias'}),
                ],
            })
            vals['survey_id'] = survey.id
            
        return super(GestorPropuesta, self).create(vals_list)

    def action_aprobacion_final(self):
        """Aprobar propuesta y crear Evento + Calendario"""
        for record in self:
            # 1. Crear el Evento en nuestro modelo logístico
            nuevo_evento = self.env['gestor.evento'].sudo().create({
                'name': record.name,
                'propuesta_id': record.id,
                'alumno_id': record.alumno_id.id,
                'fecha_inicio': fields.Datetime.now(),
            })

            # 2. Crear la cita en el Calendario oficial de Odoo
            self.env['calendar.event'].sudo().create({
                'name': f"[EVENTO] {record.name}",
                'start': fields.Datetime.now(),
                'stop': fields.Datetime.now() + timedelta(hours=2),
                'description': f"Evento aprobado de {record.alumno_id.name}",
            })

            # 3. Cambiar el estado de la propuesta
            record.write({'state': 'aprobado'})
        return True

    def action_abrir_votacion(self):
        self.write({'state': 'votacion'})

    def action_enviar_a_profesor(self):
        if self.votos_count < self.asistencia_minima:
            raise exceptions.UserError(f"Faltan {self.asistencia_minima - self.votos_count} votos.")
        self.write({'state': 'revision_profesor'})

    def action_aprobar_profesor(self):
        self.write({'state': 'aprobado_profesor'})

    def action_aprobacion_final(self):
        self.write({'state': 'aprobado'})

    def action_test_encuesta(self):
        self.ensure_one()
        return self.survey_id.action_test_survey()
        