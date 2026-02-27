package services

import (
	"context"
	"encoding/json"

	"github.com/helpnet/backend/internal/models"
	"gorm.io/gorm"
)

type JobService struct {
	db *gorm.DB
}

func NewJobService(db *gorm.DB) *JobService {
	return &JobService{db: db}
}

type CreateJobInput struct {
	EmployerID    uint              `json:"employer_id" binding:"required"`
	Title         string            `json:"title" binding:"required"`
	Category      string            `json:"category" binding:"required"`
	Description   string            `json:"description" binding:"required"`
	Requirements  string            `json:"requirements"`
	SalaryMin     int               `json:"salary_min" binding:"required,min=0"`
	SalaryMax     int               `json:"salary_max" binding:"required,min=0"`
	IsNegotiable  bool              `json:"is_negotiable"`
	Benefits      []string          `json:"benefits"`
	WorkType      models.WorkType   `json:"work_type"`
	WorkHours     string            `json:"work_hours"`
	Province      string            `json:"province" binding:"required"`
	City          string            `json:"city" binding:"required"`
	District      string            `json:"district"`
	Address       string            `json:"address"`
	Latitude      float64           `json:"latitude"`
	Longitude     float64           `json:"longitude"`
	ContactPerson string            `json:"contact_person"`
	ContactPhone  string            `json:"contact_phone"`
}

type ListJobsInput struct {
	Page      int    `form:"page" binding:"min=1"`
	PageSize  int    `form:"page_size" binding:"min=1,max=100"`
	Category  string `form:"category"`
	Province  string `form:"province"`
	City      string `form:"city"`
	Keyword   string `form:"keyword"`
	WorkType  string `form:"work_type"`
	SalaryMin int    `form:"salary_min"`
	SalaryMax int    `form:"salary_max"`
}

type ApplyForJobInput struct {
	JobID      uint   `json:"job_id" binding:"required"`
	ResumeID   uint   `json:"resume_id" binding:"required"`
	CoverLetter string `json:"cover_letter"`
}

type CreateResumeInput struct {
	UserID            uint           `json:"user_id" binding:"required"`
	Name              string         `json:"name" binding:"required"`
	Gender            models.Gender  `json:"gender" binding:"required"`
	BirthYear         int            `json:"birth_year" binding:"required"`
	Phone             string         `json:"phone" binding:"required"`
	Email             string         `json:"email"`
	ExpectedPosition  string         `json:"expected_position"`
	ExpectedSalaryMin int            `json:"expected_salary_min"`
	ExpectedSalaryMax int            `json:"expected_salary_max"`
	ExpectedProvinces []string       `json:"expected_provinces"`
	RawExperience     string         `json:"raw_experience"`
	Skills            []string       `json:"skills"`
}

func (s *JobService) CreateJobPosting(ctx context.Context, input *CreateJobInput) (*models.JobPosition, error) {
	benefitsJSON, _ := json.Marshal(input.Benefits)

	job := models.JobPosition{
		EmployerID:    input.EmployerID,
		Title:         input.Title,
		Category:      input.Category,
		Description:   input.Description,
		Requirements:  input.Requirements,
		SalaryMin:     input.SalaryMin,
		SalaryMax:     input.SalaryMax,
		IsNegotiable:  input.IsNegotiable,
		Benefits:      models.JSON(benefitsJSON),
		WorkType:      input.WorkType,
		WorkHours:     input.WorkHours,
		Province:      input.Province,
		City:          input.City,
		District:      input.District,
		Address:       input.Address,
		Latitude:      input.Latitude,
		Longitude:     input.Longitude,
		ContactPerson: input.ContactPerson,
		ContactPhone:  input.ContactPhone,
		Status:        models.JobStatusPending,
	}

	err := s.db.Create(&job).Error
	return &job, err
}

func (s *JobService) ListJobs(ctx context.Context, input *ListJobsInput) ([]*models.JobPosition, int64, error) {
	query := s.db.Model(&models.JobPosition{}).Preload("Employer")

	if input.Category != "" {
		query = query.Where("category = ?", input.Category)
	}
	if input.Province != "" {
		query = query.Where("province = ?", input.Province)
	}
	if input.Keyword != "" {
		query = query.Where("title LIKE ?", "%"+input.Keyword+"%")
	}

	var total int64
	query.Count(&total)

	var jobs []*models.JobPosition
	offset := (input.Page - 1) * input.PageSize
	err := query.Offset(offset).Limit(input.PageSize).Find(&jobs).Error

	return jobs, total, err
}

func (s *JobService) GetJobByID(ctx context.Context, jobID uint) (*models.JobPosition, error) {
	var job models.JobPosition
	err := s.db.Preload("Employer").First(&job, jobID).Error
	return &job, err
}

func (s *JobService) ApplyForJob(ctx context.Context, applicantID uint, input *ApplyForJobInput) error {
	application := models.JobApplication{
		JobID:       input.JobID,
		ResumeID:    input.ResumeID,
		ApplicantID: applicantID,
		CoverLetter: input.CoverLetter,
		Status:      "pending",
	}
	return s.db.Create(&application).Error
}

func (s *JobService) CreateResume(ctx context.Context, input *CreateResumeInput) (*models.Resume, error) {
	provincesJSON, _ := json.Marshal(input.ExpectedProvinces)
	skillsJSON, _ := json.Marshal(input.Skills)

	resume := models.Resume{
		UserID:             input.UserID,
		Name:               input.Name,
		Gender:             input.Gender,
		BirthYear:          input.BirthYear,
		Phone:              input.Phone,
		Email:              input.Email,
		ExpectedPosition:   input.ExpectedPosition,
		ExpectedSalaryMin:  input.ExpectedSalaryMin,
		ExpectedSalaryMax:  input.ExpectedSalaryMax,
		ExpectedProvinces:  models.JSON(provincesJSON),
		Skills:             models.JSON(skillsJSON),
		Status:             models.ResumeStatusDraft,
	}

	err := s.db.Create(&resume).Error
	return &resume, err
}

func (s *JobService) PublishResume(ctx context.Context, resumeID, userID uint) error {
	return s.db.Model(&models.Resume{}).Where("id = ? AND user_id = ?", resumeID, userID).Update("status", models.ResumeStatusPublished).Error
}

func (s *JobService) GetApplications(ctx context.Context, employerID uint, page, pageSize int) ([]*models.JobApplication, int64, error) {
	query := s.db.Model(&models.JobApplication{}).Preload("Job").Preload("Resume").Preload("Applicant").
		Joins("JOIN job_positions ON job_positions.id = job_applications.job_id").
		Where("job_positions.employer_id = ?", employerID)

	var total int64
	query.Count(&total)

	var applications []*models.JobApplication
	offset := (page - 1) * pageSize
	err := query.Offset(offset).Limit(pageSize).Find(&applications).Error

	return applications, total, err
}
