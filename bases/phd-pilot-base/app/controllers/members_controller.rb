class MembersController < ApplicationController
  before_action :redirect_member_from_staff_area
  before_action :set_member, only: [ :show, :edit, :update ]

  def index
    @members = Member.search(params[:q]).order(:last_name, :first_name)
  end

  def show
    @current_membership = @member.current_membership
    @memberships = @member.memberships.includes(:membership_plan).order(starts_on: :desc)
    @enrollments = @member.enrollments.includes(:class_session).order(enrolled_at: :desc)
    @scheduled_classes = ClassSession.scheduled.where("starts_at >= ?", Time.current).order(:starts_at)
  end

  def new
    @member = Member.new
  end

  def create
    @member = Member.new(member_params)

    if @member.save
      redirect_to @member, notice: "Member was successfully created."
    else
      render :new, status: :unprocessable_entity
    end
  end

  def edit
  end

  def update
    if @member.update(member_params)
      redirect_to @member, notice: "Member was successfully updated."
    else
      render :edit, status: :unprocessable_entity
    end
  end

  private

  def set_member
    @member = Member.find(params[:id])
  end

  def member_params
    params.require(:member).permit(:first_name, :last_name, :email, :phone, :status)
  end
end
