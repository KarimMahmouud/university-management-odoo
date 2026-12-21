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
    
    f_name = fields.Char(tracking=True)
    age = fields.Integer(string='Age',compute='_compute_age',tracking=True)
    gender = fields.Selection([('male', 'Male'), ('female', 'Female')], string='Gender',tracking=True)
    address = fields.Char('Address',tracking=True)
    email = fields.Char('Email',tracking=True)
    birthday = fields.Date('Birthday',tracking=True )
    department_id = fields.Many2one('university.department', string='Department',tracking=True)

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
    state = fields.Selection([
    ('new', 'New'),
    ('review', 'Under Review'),
    ('approved', 'Approved'),
    ('rejected', 'Rejected'),
        ], string='Status', default='new', tracking=True)
    def action_submit(self):
        for record in self:
            record.state = 'review'
    def action_approve(self):
        for record in self:
            record.state = 'approved'
    def action_reject(self):
        for record in self:
            record.state = 'rejected'