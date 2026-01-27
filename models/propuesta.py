from odoo import models, fields, api, exceptions

class GestorPropuesta(models.Model):
    _name = 'gestor.propuesta'
    _description = 'Propuesta de Evento'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Título', required=True, tracking=True)
    alumno_id = fields.Many2one('res.users', string='Alumno', default=lambda self: self.env.user)
    survey_id = fields.Many2one('survey.survey', string='Encuesta de Asistencia', required=True)
    asistencia_minima = fields.Integer(string='Mínimo Requerido', default=10)
    votos_count = fields.Integer(string='Votos Recibidos', compute='_compute_votos', store=True)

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
                # Contamos las respuestas completadas en la encuesta vinculada
                record.votos_count = self.env['survey.user_input'].search_count([
                    ('survey_id', '=', record.survey_id.id),
                    ('state', '=', 'done')
                ])
            else:
                record.votos_count = 0

    # --- MÉTODOS DE ACCIÓN (BOTONES) ---

    def action_abrir_votacion(self):
        """Pasa el evento a estado de votación"""
        self.write({'state': 'votacion'})

    def action_enviar_a_profesor(self):
        """El alumno envía al profesor si supera el mínimo de votos"""
        if self.votos_count < self.asistencia_minima:
            raise exceptions.UserError(
                f"No puedes enviar a revisión. Faltan {self.asistencia_minima - self.votos_count} votos."
            )
        self.write({'state': 'revision_profesor'})

    def action_aprobar_profesor(self):
        """El profesor da su visto bueno inicial"""
        self.write({'state': 'aprobado_profesor'})

    def action_aprobacion_final(self):
        """La administración aprueba definitivamente"""
        self.write({'state': 'aprobado'})