from odoo import models, fields, api
from odoo.exceptions import ValidationError

class Department(models.Model):
    _name = 'university.department'
    _description = 'University Department'

    name = fields.Char(string='Department Name', required=True)
    student_ids = fields.One2many('university.student', 'department_id', string='Students')

class student(models.Model):
    _name = 'university.student'
    _description = 'university.student'
    _inherit = ['mail.thread']
    
    f_name = fields.Char()
    age = fields.Integer(string='Age',compute='_compute_age')
    gender = fields.Selection([('male', 'Male'), ('female', 'Female')], string='Gender')
    address = fields.Char('Address')
    email = fields.Char('Email')
    birthday = fields.Date('Birthday')
    department_id = fields.Many2one('university.department', string='Department')

    @api.depends('birthday')
    def _compute_age(self):
        for record in self:
            if record.birthday:
                today = fields.Date.today()
                record.age = (
                    today.year - record.birthday.year
                    - (
                        (today.month, today.day)
                        < (record.birthday.month, record.birthday.day)
                    )
                )
            else:
                record.age = 0

    @api.constrains('birthday')
    def _check_birthday(self):
        for record in self:
            if record.birthday:
                if record.birthday > fields.Date.today():
                    raise ValidationError("Birthday cannot be in the future!")