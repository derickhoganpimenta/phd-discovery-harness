# frozen_string_literal: true

require "rails_helper"

RSpec.describe ClassSession do
  describe "#cancel!" do
    it "cancels a scheduled class with a reason" do
      class_session = class_sessions(:yoga)
      class_session.cancel!(reason: "Weather conditions")

      expect(class_session).to be_cancelled
      expect(class_session.cancellation_reason).to eq("Weather conditions")
      expect(class_session.cancelled_at).not_to be_nil
    end

    it "requires a reason" do
      class_session = class_sessions(:yoga)

      expect { class_session.cancel!(reason: "") }.to raise_error(ArgumentError)
    end

    it "cannot cancel an already cancelled class" do
      class_session = class_sessions(:cancelled)

      expect { class_session.cancel!(reason: "Again") }.to raise_error(ActiveRecord::RecordInvalid)
    end

    it "cannot cancel a completed class" do
      class_session = class_sessions(:completed)

      expect { class_session.cancel!(reason: "Too late") }.to raise_error(ActiveRecord::RecordInvalid)
    end
  end

  describe "#complete!" do
    it "completes a scheduled class" do
      class_session = class_sessions(:yoga)
      class_session.complete!

      expect(class_session).to be_completed
    end
  end

  describe "validations" do
    it "requires ends_at to be after starts_at" do
      class_session = described_class.new(
        title: "Invalid",
        starts_at: Time.zone.local(2025, 9, 1, 10, 0),
        ends_at: Time.zone.local(2025, 9, 1, 9, 0),
        capacity: 10
      )

      expect(class_session).not_to be_valid
      expect(class_session.errors[:ends_at]).to include("must be after start time")
    end
  end
end
