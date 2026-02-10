from odoo import models, fields, api

class GestorEvento(models.Model):
    _name = 'gestor.evento'
    _description = 'Evento Confirmado'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Nombre del Evento', required=True)
    propuesta_id = fields.Many2one('gestor.propuesta', string='Propuesta Origen', readonly=True)
    alumno_id = fields.Many2one('res.users', string='Organizador', readonly=True)

    fecha_inicio = fields.Datetime(string='Fecha de Inicio', required=True)
    fecha_fin = fields.Datetime(string='Fecha de Fin')
    lugar = fields.Char(string='Ubicación', placeholder='Ej. Gimnasio, Aula 4...')

    state = fields.Selection([
        ('programado', 'Programado'),
        ('en_curso', 'En Curso'),
        ('finalizado', 'Finalizado'),
        ('cancelado', 'Cancelado'),
    ], default='programado', tracking=True)