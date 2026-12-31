
package com.audiotrack.repository;

import com.audiotrack.beans.AudioFile;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public interface AudioFileRepository
        extends JpaRepository<AudioFile, Long> {

    Optional<AudioFile> findByAudioCode(String audioCode);

    boolean existsByAudioCode(String audioCode);
}
