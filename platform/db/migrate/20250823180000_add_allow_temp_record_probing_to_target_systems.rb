# frozen_string_literal: true

class AddAllowTempRecordProbingToTargetSystems < ActiveRecord::Migration[8.1]
  def change
    add_column :target_systems, :allow_temp_record_probing, :boolean, default: false, null: false
  end
end
