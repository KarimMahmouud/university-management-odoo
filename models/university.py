from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError

class Department(models.Model):
    _name = 'university.department'
    _description = 'University Department'

    name = fields.Char(string='Department Name', required=True)
    student_ids = fields.One2many('university.student', 'department_id', string='Students')
    admission_ids = fields.One2many('university.admission','department_id',string='Admission Applications')
    faculty_id = fields.Many2one('university.faculty', string='Faculty' , required=True)
    course_ids = fields.Many2many(
        'university.course',
        'university_course_department_rel',
        'department_id',
        'course_id',
        string='Courses',
        tracking=True,
    )

class student(models.Model):
    _name = 'university.student'
    _description = 'university.student'
    _inherit = ['mail.thread']
    
    f_name = fields.Char(string='Name' , tracking=True)
    _rec_name = 'f_name'
    age = fields.Integer(string='Age',compute='_compute_age',tracking=True)
    gender = fields.Selection([('male', 'Male'), ('female', 'Female')], string='Gender',tracking=True)
    address = fields.Char('Address',tracking=True)
    email = fields.Char('Email',tracking=True)
    birthday = fields.Date('Birthday',tracking=True)
    department_id = fields.Many2one('university.department', string='Department',tracking=True)
    department_course_ids = fields.Many2many(
    related='department_id.course_ids',
    string='Department Courses',
    readonly=True
    )
    registration_ids = fields.One2many(
    'university.course.registration',
    'student_id',
    string='Course Registrations'
    )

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
    
class Admission(models.Model):
    _name = 'university.admission'
    _description = 'University Admission'
    _inherit = ['mail.thread']

    application_number = fields.Char(
    string='Application Number',
    required=True,
    copy=False,
    readonly=True,
    default='New'
    )

    applicant_name = fields.Char(
        string='Applicant Name',
        required=True,
        tracking=True
    )

    email = fields.Char(
        string='Email',
        required=True,
        tracking=True
    )

    birthday = fields.Date(
        string='Birthday',
        tracking=True
    )

    gender = fields.Selection([
        ('male', 'Male'),
        ('female', 'Female'),
    ], string='Gender', tracking=True)

    address = fields.Char(
        string='Address',
        tracking=True
    )

    faculty_id = fields.Many2one(
    'university.faculty',
    string='Faculty',
    required=True
    )

    department_id = fields.Many2one(
        'university.department',
        string='Applied Department',
        required=True,
        tracking=True
    )

    student_id = fields.Many2one(
    'university.student',
    string='Created Student',
    readonly=True,
    copy=False,
    tracking=True
    )
    _student_id_unique = models.Constraint(
    'UNIQUE(student_id)',
    'A student can only be linked to one admission application.'
    )

    rejection_reason = fields.Text(
    string='Rejection Reason',
    tracking=True,
    )

    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('review', 'Under Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ], string='Status', default='draft', tracking=True, readonly=True)

    def _check_admission_manager(self):
        if not self.env.user.has_group('university.univ_manger'):
            raise UserError(
                "Only admission managers can perform this action."
            )

    def action_submit(self):
        for record in self:
            if record.state != 'draft':
                raise UserError("Only draft applications can be submitted.")

            record.state = 'submitted'


    def action_review(self):
        self._check_admission_manager()
        for record in self:
            if record.state != 'submitted':
                raise UserError("Only submitted applications can be reviewed.")

            record.state = 'review'


    def action_approve(self):
        self._check_admission_manager()
        for record in self:
            if record.state != 'review':
                raise UserError("Only applications under review can be approved.")

            if record.student_id:
                raise UserError("A student has already been created for this application.")

            student = self.env['university.student'].create({
                'f_name': record.applicant_name,
                'email': record.email,
                'birthday': record.birthday,
                'gender': record.gender,
                'address': record.address,
                'department_id': record.department_id.id,
            })

            record.write({
                'student_id': student.id,
                'state': 'approved',
            })

    @api.onchange('faculty_id')
    def _onchange_faculty_id(self):
        self.department_id = False


    def action_reject(self):
        self._check_admission_manager()

        for record in self:
            if record.state != 'review':
                raise UserError("Only applications under review can be rejected.")

            if not record.rejection_reason:
                raise UserError("Please enter a rejection reason before rejecting.")

            record.state = 'rejected'

    
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('application_number', 'New') == 'New':
                vals['application_number'] = self.env[
                    'ir.sequence'
                ].next_by_code('university.admission') or 'New'

        return super().create(vals_list)

    @api.constrains('email')
    def _check_duplicate_email(self):
        for record in self:
            if record.email:
                duplicate = self.search([
                    ('id', '!=', record.id),
                    ('email', '=ilike', record.email.strip())
                ], limit=1)

                if duplicate:
                    raise ValidationError(
                        "This email is already used in another admission application."
                )
    @api.constrains('faculty_id', 'department_id')
    def _check_faculty_department(self):
        for record in self:
            if (
                record.faculty_id
                and record.department_id
                and record.department_id.faculty_id != record.faculty_id
            ):
                raise ValidationError(
                    "The selected department does not belong to the selected faculty."
                )

class Faculty(models.Model):
    _name = 'university.faculty'
    _description = 'University Faculty'
    _inherit = ['mail.thread']

    name = fields.Char(string='Faculty Name', required=True , tracking=True)
    code = fields.Char(string='Faculty Code', required=True , tracking=True)
    description = fields.Text(string='Description')
    active = fields.Boolean(string='Active', default=True)
    department_ids = fields.One2many('university.department', 'faculty_id', string='Departments')
    _code_unique = models.Constraint(
    'UNIQUE(code)',
    'Faculty code must be unique!'
    )

class Course(models.Model):
    _name = 'university.course'
    _description = 'University Course'
    _inherit = ['mail.thread']

    name = fields.Char(string='Course Name', required=True, tracking=True)
    code = fields.Char(string='Course Code', required=True, tracking=True,)
    description = fields.Text(string='Description')
    active = fields.Boolean(string='Active', default=True)
    credit_hours = fields.Integer(string='Credit Hours', required=True, tracking=True)
    department_ids = fields.Many2many(
    'university.department',
    'university_course_department_rel',
    'course_id',
    'department_id',
    string='Departments',
    tracking=True,
    )
    _code_unique = models.Constraint(
    'UNIQUE(code)',
    'Course code must be unique!'
    )
    registration_ids = fields.One2many(
    'university.course.registration',
    'course_id',
    string='Course Registrations'
    )

class CourseRegistration(models.Model):
    _name = 'university.course.registration'
    _description = 'Course Registration'
    _inherit = ['mail.thread']

    student_id = fields.Many2one(
        'university.student',
        string='Student',
        required=True,
        tracking=True
    )

    course_id = fields.Many2one(
        'university.course',
        string='Course',
        required=True,
        tracking=True
    )

    registration_date = fields.Date(
        string='Registration Date',
        default=fields.Date.today,
        tracking=True
    )

    state = fields.Selection(
        [
            ('registered', 'Registered'),
            ('cancelled', 'Cancelled'),
            ('completed', 'Completed')
        ],
        string='Status',
        default='registered',
        tracking=True
    )

    department_id = fields.Many2one(
    'university.department',
    string='Student Department',
    related='student_id.department_id',
    store=True,
    readonly=True
    )

    _unique_student_course = models.Constraint(
    'UNIQUE(student_id, course_id)',
    'A student cannot register for the same course twice!'
    )

    @api.constrains('student_id', 'course_id')
    def _check_course_department(self):
        for record in self:
            if (
                record.student_id
                and record.course_id
                and record.student_id.department_id not in record.course_id.department_ids
            ):
                raise ValidationError(
                    "The selected course does not belong to the student's department!"
                )