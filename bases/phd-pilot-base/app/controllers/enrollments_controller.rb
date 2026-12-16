class EnrollmentsController < ApplicationController
  before_action :redirect_member_from_staff_area

  def new
    if params[:member_id]
      @member = Member.find(params[:member_id])
      @class_sessions = ClassSession.scheduled.where("starts_at >= ?", Time.current).order(:starts_at)
    elsif params[:class_session_id]
      @class_session = ClassSession.find(params[:class_session_id])
      @members = Member.active
                       .where.not(id: @class_session.enrollments.active.select(:member_id))
                       .order(:last_name, :first_name)
    else
      redirect_to root_path, alert: "Invalid enrollment path."
    end
  end

  def create
    @enrollment = Enrollment.new(enrollment_params.merge(enrolled_at: Time.current, status: :active))

    if @enrollment.save
      redirect_to enrollment_redirect_path(@enrollment), notice: "Member was enrolled successfully."
    else
      if params[:enrollment][:member_id].present?
        @member = Member.find(params[:enrollment][:member_id])
        @class_sessions = ClassSession.scheduled.where("starts_at >= ?", Time.current).order(:starts_at)
      else
        @class_session = ClassSession.find(params[:enrollment][:class_session_id])
        @members = Member.active
                         .where.not(id: @class_session.enrollments.active.select(:member_id))
                         .order(:last_name, :first_name)
      end
      render :new, status: :unprocessable_entity
    end
  end

  def destroy
    @enrollment = Enrollment.find(params[:id])
    @enrollment.cancel!
    redirect_to enrollment_redirect_path(@enrollment), notice: "Enrollment was cancelled."
  end

  private

  def enrollment_params
    params.require(:enrollment).permit(:member_id, :class_session_id)
  end

  def enrollment_redirect_path(enrollment)
    if params[:return_to] == "member"
      enrollment.member
    else
      enrollment.class_session
    end
  end
end
