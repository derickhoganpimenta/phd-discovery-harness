class MembershipsController < ApplicationController
  before_action :redirect_member_from_staff_area
  before_action :require_admin, only: [ :new, :create ]
  before_action :set_membership, except: [ :new, :create, :index ]

  def index
    @memberships = Membership.includes(:member, :membership_plan).order(starts_on: :desc)
  end

  def show
  end

  def new
    @membership = Membership.new(starts_on: Date.current)
    @members = Member.active.order(:last_name, :first_name)
    @membership_plans = MembershipPlan.where(active: true).order(:name)
  end

  def create
    @membership = Membership.new(membership_params)
    @members = Member.active.order(:last_name, :first_name)
    @membership_plans = MembershipPlan.where(active: true).order(:name)

    if @membership.save
      redirect_to @membership, notice: "Membership was successfully created."
    else
      render :new, status: :unprocessable_entity
    end
  end

  def suspend
  end

  def update_suspend
    @membership.suspend!(reason: params[:suspension_reason])
    redirect_to @membership, notice: "Membership was suspended."
  rescue ArgumentError, ActiveRecord::RecordInvalid => e
    flash.now[:alert] = e.message
    render :suspend, status: :unprocessable_entity
  end

  def reactivate
    @membership.reactivate!
    redirect_to @membership, notice: "Membership was reactivated."
  rescue ActiveRecord::RecordInvalid => e
    redirect_to @membership, alert: e.message
  end

  def cancel
  end

  def update_cancel
    @membership.cancel!
    redirect_to @membership, notice: "Membership was cancelled."
  rescue ActiveRecord::RecordInvalid => e
    redirect_to @membership, alert: e.message
  end

  private

  def set_membership
    @membership = Membership.find(params[:id])
  end

  def membership_params
    params.require(:membership).permit(:member_id, :membership_plan_id, :starts_on, :ends_on)
  end
end
