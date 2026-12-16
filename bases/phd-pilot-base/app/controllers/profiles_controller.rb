class ProfilesController < ApplicationController
  before_action :require_member_role
  before_action :set_member

  def show
    @membership = @member.current_membership
    @memberships = @member.memberships.order(starts_on: :desc)
    @enrollments = @member.enrollments.includes(:class_session).order(enrolled_at: :desc)
  end

  private

  def set_member
    @member = current_user.member
    return if @member

    redirect_to root_path, alert: "No member profile linked to your account."
  end
end
