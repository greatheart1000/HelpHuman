package handlers

import (
	"net/http"
	"strconv"

	"github.com/gin-gonic/gin"
	"github.com/helpnet/backend/internal/middleware"
	"github.com/helpnet/backend/internal/services"
)

type JobHandler struct {
	jobService *services.JobService
}

func NewJobHandler(jobService *services.JobService) *JobHandler {
	return &JobHandler{
		jobService: jobService,
	}
}

// CreateJobPosting handles creating a job posting
// @Summary Create job posting
// @Description Create a new job posting
// @Tags jobs
// @Accept json
// @Produce json
// @Security Bearer
// @Param input body services.CreateJobInput true "Job data"
// @Success 200 {object} middleware.Response
// @Router /jobs [post]
func (h *JobHandler) CreateJobPosting(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	var input services.CreateJobInput
	if err := c.ShouldBindJSON(&input); err != nil {
		middleware.ValidationErrorResponse(c, err.Error())
		return
	}

	input.EmployerID = userID

	job, err := h.jobService.CreateJobPosting(c.Request.Context(), &input)
	if err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessResponse(c, gin.H{
		"job_id": job.ID,
		"status": job.Status,
	})
}

// ListJobs handles listing job postings
// @Summary List jobs
// @Description Get paginated list of job postings with filters
// @Tags jobs
// @Accept json
// @Produce json
// @Param page query int false "Page number" default(1)
// @Param page_size query int false "Page size" default(20)
// @Param category query string false "Job category"
// @Param province query string false "Province"
// @Param city query string false "City"
// @Param keyword query string false "Search keyword"
// @Param work_type query string false "Work type"
// @Param salary_min query int false "Minimum salary"
// @Param salary_max query int false "Maximum salary"
// @Success 200 {object} middleware.Response
// @Router /jobs [get]
func (h *JobHandler) ListJobs(c *gin.Context) {
	var input services.ListJobsInput
	if err := c.ShouldBindQuery(&input); err != nil {
		input.Page = 1
		input.PageSize = 20
	}

	jobs, total, err := h.jobService.ListJobs(c.Request.Context(), &input)
	if err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessPaginatedResponse(c, total, input.Page, input.PageSize, jobs)
}

// GetJob handles getting a job by ID
// @Summary Get job details
// @Description Get detailed information about a job posting
// @Tags jobs
// @Accept json
// @Produce json
// @Param id path int true "Job ID"
// @Success 200 {object} middleware.Response
// @Router /jobs/{id} [get]
func (h *JobHandler) GetJob(c *gin.Context) {
	idStr := c.Param("id")
	jobID, err := strconv.ParseUint(idStr, 10, 32)
	if err != nil {
		middleware.ValidationErrorResponse(c, "Invalid job ID")
		return
	}

	job, err := h.jobService.GetJobByID(c.Request.Context(), uint(jobID))
	if err != nil {
		middleware.ErrorResponse(c, 10004, err.Error())
		return
	}

	middleware.SuccessResponse(c, job)
}

// ApplyForJob handles applying for a job
// @Summary Apply for job
// @Description Submit a job application
// @Tags jobs
// @Accept json
// @Produce json
// @Security Bearer
// @Param id path int true "Job ID"
// @Param input body services.ApplyForJobInput true "Application data"
// @Success 200 {object} middleware.Response
// @Router /jobs/{id}/apply [post]
func (h *JobHandler) ApplyForJob(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	idStr := c.Param("id")
	jobID, err := strconv.ParseUint(idStr, 10, 32)
	if err != nil {
		middleware.ValidationErrorResponse(c, "Invalid job ID")
		return
	}

	var input services.ApplyForJobInput
	if err := c.ShouldBindJSON(&input); err != nil {
		middleware.ValidationErrorResponse(c, err.Error())
		return
	}

	input.JobID = uint(jobID)

	if err := h.jobService.ApplyForJob(c.Request.Context(), userID, &input); err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessMessage(c, "投递成功")
}

// CreateResume handles creating or updating a resume
// @Summary Create resume
// @Description Create or update a resume with AI optimization
// @Tags jobs
// @Accept json
// @Produce json
// @Security Bearer
// @Param input body services.CreateResumeInput true "Resume data"
// @Success 200 {object} middleware.Response
// @Router /resumes [post]
func (h *JobHandler) CreateResume(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	var input services.CreateResumeInput
	if err := c.ShouldBindJSON(&input); err != nil {
		middleware.ValidationErrorResponse(c, err.Error())
		return
	}

	input.UserID = userID

	resume, err := h.jobService.CreateResume(c.Request.Context(), &input)
	if err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessResponse(c, gin.H{
		"resume_id": resume.ID,
		"status":    resume.Status,
	})
}

// PublishResume handles publishing a resume
// @Summary Publish resume
// @Description Make resume visible to employers
// @Tags jobs
// @Accept json
// @Produce json
// @Security Bearer
// @Param id path int true "Resume ID"
// @Success 200 {object} middleware.Response
// @Router /resumes/{id}/publish [put]
func (h *JobHandler) PublishResume(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	idStr := c.Param("id")
	resumeID, err := strconv.ParseUint(idStr, 10, 32)
	if err != nil {
		middleware.ValidationErrorResponse(c, "Invalid resume ID")
		return
	}

	if err := h.jobService.PublishResume(c.Request.Context(), uint(resumeID), userID); err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessMessage(c, "简历已发布")
}

// GetApplications handles getting applications for employer
// @Summary Get applications
// @Description Get list of job applications for employer's postings
// @Tags jobs
// @Accept json
// @Produce json
// @Security Bearer
// @Param page query int false "Page number" default(1)
// @Param page_size query int false "Page size" default(20)
// @Success 200 {object} middleware.Response
// @Router /jobs/applications [get]
func (h *JobHandler) GetApplications(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	page, _ := strconv.Atoi(c.DefaultQuery("page", "1"))
	pageSize, _ := strconv.Atoi(c.DefaultQuery("page_size", "20"))

	applications, total, err := h.jobService.GetApplications(c.Request.Context(), userID, page, pageSize)
	if err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessPaginatedResponse(c, total, page, pageSize, applications)
}

// RegisterRoutes registers job routes
func (h *JobHandler) RegisterRoutes(r *gin.RouterGroup) {
	jobs := r.Group("/jobs")
	{
		jobs.GET("", h.ListJobs)
		jobs.GET("/:id", h.GetJob)

		// Authenticated routes
		auth := jobs.Group("")
		auth.Use(middleware.AuthMiddleware())
		{
			auth.POST("", h.CreateJobPosting)
			auth.POST("/:id/apply", h.ApplyForJob)
			auth.GET("/applications", h.GetApplications)
		}
	}

	resumes := r.Group("/resumes")
	resumes.Use(middleware.AuthMiddleware())
	{
		resumes.POST("", h.CreateResume)
		resumes.PUT("/:id/publish", h.PublishResume)
	}
}
