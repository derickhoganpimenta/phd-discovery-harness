class ClassSessionsController < ApplicationController
  before_action :redirect_member_from_staff_area, except: [ :index, :show ]
  before_action :require_admin, only: [ :new, :create, :edit, :update, :complete ]
  before_action :set_class_session, only: [ :show, :edit, :update, :cancel, :update_cancel, :complete ]

  def index
    @class_sessions = ClassSession.order(starts_at: :desc)
  end

  def show
    @enrollments = @class_session.enrollments.includes(:member).order(enrolled_at: :desc)
    @available_members = Member.active
                               .where.not(id: @class_session.enrollments.active.select(:member_id))
                               .order(:last_name, :first_name)
  end

  def new
    @class_session = ClassSession.new(
      starts_at: 1.day.from_now.change(hour: 10, min: 0),
      ends_at: 1.day.from_now.change(hour: 11, min: 0),
      capacity: 10
    )
  end

  def create
    @class_session = ClassSession.new(class_session_params)

    if @class_session.save
      redirect_to @class_session, notice: "Class was successfully created."
    else
      render :new, status: :unprocessable_entity
    end
  end

  def edit
  end

  def update
    if @class_session.update(class_session_params)
      redirect_to @class_session, notice: "Class was successfully updated."
    else
      render :edit, status: :unprocessable_entity
    end
  end

  def cancel
  end

  def update_cancel
    @class_session.cancel!(
      reason: params[:cancellation_reason],
      notify_members: params[:notify_members] == "1"
    )
    redirect_to @class_session, notice: "Class was cancelled."
  rescue ArgumentError, ActiveRecord::RecordInvalid => e
    flash.now[:alert] = e.message
    render :cancel, status: :unprocessable_entity
  end

  def complete
    @class_session.complete!
    redirect_to @class_session, notice: "Class was marked as completed."
  rescue ActiveRecord::RecordInvalid => e
    redirect_to @class_session, alert: e.message
  end

  private

  def set_class_session
    @class_session = ClassSession.find(params[:id])
  end

  def class_session_params
    params.require(:class_session).permit(:title, :description, :starts_at, :ends_at, :capacity)
  end
end
